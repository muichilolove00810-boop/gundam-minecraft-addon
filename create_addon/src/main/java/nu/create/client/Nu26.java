package nu.create.client;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.logging.LogUtils;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import nu.create.GundamCreate;
import nu.create.NuData;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.slf4j.Logger;

/**
 * 26.3 아이템 모델을 1.21.1 에서 그린다. 기체 부품(아이템 디스플레이), 조종석, 손에 든 것 모두.
 * 아이템 정의: assets/&lt;ns&gt;/nu26/items/&lt;path&gt;.json (model / condition keybind_down·custom_model_data / select display_context·custom_model_data / composite / empty)
 * 모델: assets/&lt;ns&gt;/nu26/models/&lt;path&gt;.json (축 여러 개 회전, tintindex, light_emission, display), 그림: assets/&lt;ns&gt;/textures/nu26/&lt;path&gt;.png
 * 그림은 블록 아틀라스에 넣지 않고 장마다 따로 그린다 (기체 그림이 모두 합쳐 아틀라스 한도를 넘는다). 움직이는 그림(.mcmeta)은 칸을 골라 그린다.
 * 1인칭 숨김 (26.3 에서는 셰이더): 조종 중인 기체는 하늘 빛 15 / 블록 빛 2 (빛나는 면은 15) 로 켜지고 색의 아래 3 비트에 부위 번호가 있다.
 * 그 부위가 카메라가 보는 자리 (hide.json 의 상자) 에 있으면 그리지 않는다.
 */
public final class Nu26 {
    private Nu26() {}

    private static final Logger LOG = LogUtils.getLogger();
    private static final Map<ResourceLocation, Optional<Node>> DEFS = new HashMap<>();
    private static final Map<ResourceLocation, Optional<Model>> MODELS = new HashMap<>();
    private static final Map<ResourceLocation, Anim> ANIMS = new HashMap<>();
    private static final Map<String, KeyMapping> KEYS = new HashMap<>();
    private static float[][] hide;
    /** 조종석 1인칭 (조종간·기체 팔) 을 그리는 동안은 숨김 표식을 보지 않는다 */
    public static boolean noHide;
    private static final Vector3f V = new Vector3f();

    /** 자원 다시 불러오기 (F3+T) 때 */
    public static void clear() {
        DEFS.clear();
        MODELS.clear();
        ANIMS.clear();
        KEYS.clear();
        hide = null;
    }

    // ---------- 아이템 정의 ----------
    private interface Node {
        void collect(Eval e, List<Leaf> out);
    }

    private record Eval(ItemDisplayContext ctx, NuData.Cmd cmd) {}

    private record Leaf(Model model, int[] tints) {}

    private record Tint(int index, int dflt) {}

    private record ModelNode(ResourceLocation id, Tint[] tints) implements Node {
        @Override
        public void collect(Eval e, List<Leaf> out) {
            Model m = model(id);
            if (m == null) return;
            int[] c = new int[tints.length];
            for (int i = 0; i < tints.length; i++) {
                Tint t = tints[i];
                c[i] = e.cmd != null && t.index < e.cmd.colors().size() ? e.cmd.colors().get(t.index) : t.dflt;
            }
            out.add(new Leaf(m, c));
        }
    }

    private record KeyNode(String key, Node on, Node off) implements Node {
        @Override
        public void collect(Eval e, List<Leaf> out) {
            KeyMapping k = KEYS.computeIfAbsent(key, n -> {
                for (KeyMapping m : Minecraft.getInstance().options.keyMappings) if (m.getName().equals(n)) return m;
                return null;
            });
            (k != null && k.isDown() ? on : off).collect(e, out);
        }
    }

    private record FlagNode(int index, Node on, Node off) implements Node {      // condition custom_model_data: flags[index]
        @Override
        public void collect(Eval e, List<Leaf> out) {
            (e.cmd != null && index < e.cmd.flags().size() && e.cmd.flags().get(index) ? on : off).collect(e, out);
        }
    }

    private record SelectNode(boolean context, int index, Map<String, Node> cases, Node fallback) implements Node {
        @Override
        public void collect(Eval e, List<Leaf> out) {
            String v = context ? e.ctx.getSerializedName() : e.cmd != null && index < e.cmd.strings().size() ? e.cmd.strings().get(index) : null;
            Node n = v == null ? null : cases.get(v);
            (n != null ? n : fallback).collect(e, out);
        }
    }

    private record ListNode(Node[] parts) implements Node {
        @Override
        public void collect(Eval e, List<Leaf> out) {
            for (Node n : parts) n.collect(e, out);
        }
    }

    private static final Node EMPTY = (e, out) -> {};

    private static Node def(ResourceLocation id) {
        return DEFS.computeIfAbsent(id, k -> {
            JsonObject o = json(k.withPath("nu26/items/" + k.getPath() + ".json"));
            if (o == null) return Optional.empty();
            try {
                return Optional.of(node(o.getAsJsonObject("model")));
            } catch (RuntimeException ex) {
                LOG.warn("nu26 아이템 정의 {} 를 읽지 못함", k, ex);
                return Optional.empty();
            }
        }).orElse(null);
    }

    private static Node node(JsonObject o) {
        String type = o.get("type").getAsString().replace("minecraft:", "");
        switch (type) {
            case "model": {
                List<Tint> tints = new ArrayList<>();
                if (o.has("tints")) for (JsonElement t : o.getAsJsonArray("tints")) {
                    JsonObject x = t.getAsJsonObject();
                    tints.add(new Tint(x.has("index") ? x.get("index").getAsInt() : 0, x.has("default") ? color(x.get("default")) : -1));
                }
                return new ModelNode(ResourceLocation.parse(o.get("model").getAsString()), tints.toArray(Tint[]::new));
            }
            case "condition":
                if (o.get("property").getAsString().endsWith("custom_model_data"))
                    return new FlagNode(o.has("index") ? o.get("index").getAsInt() : 0, node(o.getAsJsonObject("on_true")), node(o.getAsJsonObject("on_false")));
                return new KeyNode(o.get("keybind").getAsString(), node(o.getAsJsonObject("on_true")), node(o.getAsJsonObject("on_false")));
            case "select": {
                boolean context = o.get("property").getAsString().endsWith("display_context");
                Map<String, Node> cases = new HashMap<>();
                for (JsonElement c : o.getAsJsonArray("cases")) {
                    JsonObject x = c.getAsJsonObject();
                    Node n = node(x.getAsJsonObject("model"));
                    JsonElement when = x.get("when");
                    if (when.isJsonArray()) for (JsonElement w : when.getAsJsonArray()) cases.put(w.getAsString(), n);
                    else cases.put(when.getAsString(), n);
                }
                return new SelectNode(context, o.has("index") ? o.get("index").getAsInt() : 0, cases, o.has("fallback") ? node(o.getAsJsonObject("fallback")) : EMPTY);
            }
            case "composite": {
                List<Node> parts = new ArrayList<>();
                for (JsonElement m : o.getAsJsonArray("models")) parts.add(node(m.getAsJsonObject()));
                return new ListNode(parts.toArray(Node[]::new));
            }
            case "empty":
                return EMPTY;
            default:
                throw new IllegalArgumentException("모르는 아이템 정의 " + type);
        }
    }

    private static int color(JsonElement e) {
        if (e.isJsonPrimitive()) return e.getAsInt();
        JsonArray a = e.getAsJsonArray();
        int c = 0;
        for (int k = 0; k < 3; k++) c = c << 8 | Math.round(Mth.clamp(a.get(k).getAsFloat(), 0F, 1F) * 255F);
        return c;
    }

    // ---------- 모델 ----------
    /** 면 하나 = 꼭짓점 4 개 (x y z u v) + 법선 3, 그림 번호, 색 번호, 빛 */
    private static final class Model {
        final Map<String, float[]> display = new HashMap<>();
        ResourceLocation[] textures;
        Anim[] anims;
        float[] quads;      // 면마다 23
        int[] info;         // 면마다 3: 그림, tintindex, light_emission
        int count;
    }

    private record Anim(float fw, float fh, int cols, int frames, int frametime) {}

    private static final float[][][] FACES = {      // 면마다 꼭짓점 (0 = from, 1 = to) 과 법선: down up north south west east
        {{0, 0, 1}, {0, 0, 0}, {1, 0, 0}, {1, 0, 1}, {0, -1, 0}},
        {{0, 1, 0}, {0, 1, 1}, {1, 1, 1}, {1, 1, 0}, {0, 1, 0}},
        {{1, 1, 0}, {1, 0, 0}, {0, 0, 0}, {0, 1, 0}, {0, 0, -1}},
        {{0, 1, 1}, {0, 0, 1}, {1, 0, 1}, {1, 1, 1}, {0, 0, 1}},
        {{0, 1, 0}, {0, 0, 0}, {0, 0, 1}, {0, 1, 1}, {-1, 0, 0}},
        {{1, 1, 1}, {1, 0, 1}, {1, 0, 0}, {1, 1, 0}, {1, 0, 0}}};
    private static final String[] FACE_NAMES = {"down", "up", "north", "south", "west", "east"};

    private static Model model(ResourceLocation id) {
        return MODELS.computeIfAbsent(id, k -> {
            try {
                return Optional.ofNullable(bake(k));
            } catch (RuntimeException ex) {
                LOG.warn("nu26 모델 {} 를 읽지 못함", k, ex);
                return Optional.empty();
            }
        }).orElse(null);
    }

    private static Model bake(ResourceLocation id) {
        JsonObject o = merged(id, 0);
        if (o == null) {
            LOG.warn("nu26 모델 없음 {}", id);
            return null;
        }
        Model m = new Model();
        Map<String, String> tex = new HashMap<>();
        if (o.has("textures")) for (Map.Entry<String, JsonElement> t : o.getAsJsonObject("textures").entrySet()) tex.put(t.getKey(), t.getValue().getAsString());
        List<ResourceLocation> pages = new ArrayList<>();
        List<float[]> quads = new ArrayList<>();
        List<int[]> info = new ArrayList<>();
        boolean generated = o.has("parent") && o.get("parent").getAsString().endsWith("item/generated");
        if (generated) {      // 평평한 아이템 그림 (앞뒤 두 면)
            pages.add(texture(resolve(tex, "#layer0")));
            for (int f : new int[] {2, 3}) {
                float z = f == 3 ? 8.5F : 7.5F;
                quads.add(face(FACES[f], 0, 0, z, 16, 16, z, f == 3 ? new float[] {0, 0, 16, 16} : new float[] {16, 0, 0, 16}, null));
                info.add(new int[] {0, -1, 0});
            }
            m.display.put("thirdperson_righthand", transform(new float[] {0, 3, 1}, new float[] {0, 0, 0}, new float[] {.55F, .55F, .55F}));
            m.display.put("firstperson_righthand", transform(new float[] {1.13F, 3.2F, 1.13F}, new float[] {0, -90, 25}, new float[] {.68F, .68F, .68F}));
            m.display.put("ground", transform(new float[] {0, 2, 0}, new float[] {0, 0, 0}, new float[] {.5F, .5F, .5F}));
            m.display.put("head", transform(new float[] {0, 13, 7}, new float[] {0, 180, 0}, new float[] {1, 1, 1}));
            m.display.put("fixed", transform(new float[] {0, 0, 0}, new float[] {0, 180, 0}, new float[] {1, 1, 1}));
        }
        if (o.has("elements")) for (JsonElement ee : o.getAsJsonArray("elements")) {
            JsonObject el = ee.getAsJsonObject();
            float[] a = vec(el.getAsJsonArray("from")), b = vec(el.getAsJsonArray("to"));
            Matrix3f rot = null;
            float[] origin = null;
            if (el.has("rotation")) {
                JsonObject r = el.getAsJsonObject("rotation");
                origin = vec(r.getAsJsonArray("origin"));
                float rx = f(r, "x"), ry = f(r, "y"), rz = f(r, "z");
                if (r.has("axis")) {      // 예전 형식 {axis, angle}
                    float ang = f(r, "angle");
                    String ax = r.get("axis").getAsString();
                    rx = ax.equals("x") ? ang : 0;
                    ry = ax.equals("y") ? ang : 0;
                    rz = ax.equals("z") ? ang : 0;
                }
                if (rx != 0 || ry != 0 || rz != 0)
                    rot = new Matrix3f().rotateZ(rz * Mth.DEG_TO_RAD).rotateY(ry * Mth.DEG_TO_RAD).rotateX(rx * Mth.DEG_TO_RAD);      // X 먼저, 그다음 Y, Z
            }
            int light = el.has("light_emission") ? el.get("light_emission").getAsInt() : 0;
            JsonObject faces = el.getAsJsonObject("faces");
            for (int f = 0; f < 6; f++) {
                JsonObject fc = faces.getAsJsonObject(FACE_NAMES[f]);
                if (fc == null) continue;
                ResourceLocation page = texture(resolve(tex, fc.get("texture").getAsString()));
                int pi = pages.indexOf(page);
                if (pi < 0) {
                    pi = pages.size();
                    pages.add(page);
                }
                float[] uv = fc.has("uv") ? vec(fc.getAsJsonArray("uv")) : autoUv(f, a, b);
                float[] q = face(FACES[f], a[0], a[1], a[2], b[0], b[1], b[2], uv, rot);
                if (rot != null) rotate(q, rot, origin);
                quads.add(q);
                info.add(new int[] {pi, fc.has("tintindex") ? fc.get("tintindex").getAsInt() : -1, light});
            }
        }
        if (o.has("display")) for (Map.Entry<String, JsonElement> d : o.getAsJsonObject("display").entrySet()) {
            JsonObject t = d.getValue().getAsJsonObject();
            m.display.put(d.getKey(), transform(t.has("translation") ? vec(t.getAsJsonArray("translation")) : new float[3],
                t.has("rotation") ? vec(t.getAsJsonArray("rotation")) : new float[3], t.has("scale") ? vec(t.getAsJsonArray("scale")) : new float[] {1, 1, 1}));
        }
        m.display.putIfAbsent("thirdperson_lefthand", m.display.get("thirdperson_righthand"));      // 1.21.1·26.3 과 같이 왼손은 오른손 값을 거울로
        m.display.putIfAbsent("firstperson_lefthand", m.display.get("firstperson_righthand"));
        m.display.values().removeIf(v -> v == null);
        // 그림마다 모아 둔다 (그림을 바꿀 때마다 한 번씩 그리므로)
        m.count = quads.size();
        m.quads = new float[m.count * 23];
        m.info = new int[m.count * 3];
        int n = 0;
        for (int p = 0; p < pages.size(); p++) for (int i = 0; i < quads.size(); i++) {
            if (info.get(i)[0] != p) continue;
            System.arraycopy(quads.get(i), 0, m.quads, n * 23, 23);
            System.arraycopy(info.get(i), 0, m.info, n * 3, 3);
            n++;
        }
        m.textures = pages.toArray(ResourceLocation[]::new);
        m.anims = new Anim[pages.size()];
        for (int p = 0; p < pages.size(); p++) m.anims[p] = anim(m.textures[p]);
        return m;
    }

    /** 부모 모델을 합친다 (그림 이름은 합치고, 면은 자식에 있으면 자식 것, display 는 자식이 덮는다). item/generated 부모는 그대로 둔다 */
    private static JsonObject merged(ResourceLocation id, int depth) {
        JsonObject o = json(id.withPath("nu26/models/" + id.getPath() + ".json"));
        if (o == null || depth > 8 || !o.has("parent") || o.get("parent").getAsString().endsWith("item/generated")) return o;
        JsonObject p = merged(ResourceLocation.parse(o.get("parent").getAsString()), depth + 1);
        if (p == null) return o;
        JsonObject m = p.deepCopy();
        if (!o.has("elements") && p.has("parent")) m.add("parent", p.get("parent"));
        else m.remove("parent");
        for (String k : new String[] {"textures", "display"}) if (o.has(k)) {
            JsonObject t = m.has(k) ? m.getAsJsonObject(k) : new JsonObject();
            for (Map.Entry<String, JsonElement> e : o.getAsJsonObject(k).entrySet()) t.add(e.getKey(), e.getValue());
            m.add(k, t);
        }
        if (o.has("elements")) m.add("elements", o.get("elements"));
        return m;
    }

    private static float f(JsonObject o, String k) {
        return o.has(k) ? o.get(k).getAsFloat() : 0F;
    }

    private static float[] vec(JsonArray a) {
        float[] v = new float[a.size()];
        for (int i = 0; i < v.length; i++) v[i] = a.get(i).getAsFloat();
        return v;
    }

    private static float[] autoUv(int f, float[] a, float[] b) {
        return switch (f) {
            case 0, 1 -> new float[] {a[0], a[2], b[0], b[2]};
            case 2, 3 -> new float[] {a[0], 16 - b[1], b[0], 16 - a[1]};
            default -> new float[] {a[2], 16 - b[1], b[2], 16 - a[1]};
        };
    }

    /** 꼭짓점 4 개: 0..16 픽셀 -> 0..1, uv 차례 (u0,v0) (u0,v1) (u1,v1) (u1,v0) */
    private static float[] face(float[][] t, float x0, float y0, float z0, float x1, float y1, float z1, float[] uv, Matrix3f rot) {
        float[] q = new float[23];
        float[][] uvs = {{uv[0], uv[1]}, {uv[0], uv[3]}, {uv[2], uv[3]}, {uv[2], uv[1]}};
        for (int v = 0; v < 4; v++) {
            q[v * 5] = (t[v][0] == 0 ? x0 : x1) / 16F;
            q[v * 5 + 1] = (t[v][1] == 0 ? y0 : y1) / 16F;
            q[v * 5 + 2] = (t[v][2] == 0 ? z0 : z1) / 16F;
            q[v * 5 + 3] = uvs[v][0] / 16F;
            q[v * 5 + 4] = uvs[v][1] / 16F;
        }
        q[20] = t[4][0];
        q[21] = t[4][1];
        q[22] = t[4][2];
        return q;
    }

    private static void rotate(float[] q, Matrix3f rot, float[] origin) {
        Vector3f p = new Vector3f();
        for (int v = 0; v < 4; v++) {
            p.set(q[v * 5] - origin[0] / 16F, q[v * 5 + 1] - origin[1] / 16F, q[v * 5 + 2] - origin[2] / 16F).mul(rot);
            q[v * 5] = p.x + origin[0] / 16F;
            q[v * 5 + 1] = p.y + origin[1] / 16F;
            q[v * 5 + 2] = p.z + origin[2] / 16F;
        }
        p.set(q[20], q[21], q[22]).mul(rot);
        q[20] = p.x;
        q[21] = p.y;
        q[22] = p.z;
    }

    /** 이동(픽셀 -> 블록, ±5 블록), 회전(도), 크기(±4) — 1.21.1 ItemTransform 과 같은 제한 */
    private static float[] transform(float[] t, float[] r, float[] s) {
        return new float[] {Mth.clamp(t[0], -80, 80) / 16F, Mth.clamp(t[1], -80, 80) / 16F, Mth.clamp(t[2], -80, 80) / 16F, r[0], r[1], r[2],
            Mth.clamp(s[0], -4, 4), Mth.clamp(s[1], -4, 4), Mth.clamp(s[2], -4, 4)};
    }

    private static String resolve(Map<String, String> tex, String ref) {
        for (int i = 0; i < 8 && ref.startsWith("#"); i++) ref = tex.getOrDefault(ref.substring(1), "minecraft:missingno");
        return ref;
    }

    private static ResourceLocation texture(String ref) {
        ResourceLocation r = ResourceLocation.parse(ref);
        if (r.getNamespace().equals("minecraft")) return r.withPath("textures/" + r.getPath() + ".png");      // 바닐라 그림 (조종간의 콘크리트 등)
        return r.withPath("textures/nu26/" + r.getPath() + ".png");
    }

    private static Anim anim(ResourceLocation tex) {
        return ANIMS.computeIfAbsent(tex, k -> {
            JsonObject meta = json(k.withPath(k.getPath() + ".mcmeta"));
            if (meta == null || !meta.has("animation")) return null;
            int[] size = pngSize(k);
            if (size == null) return null;
            JsonObject a = meta.getAsJsonObject("animation");
            int fw = a.has("width") ? a.get("width").getAsInt() : Math.min(size[0], size[1]);
            int fh = a.has("height") ? a.get("height").getAsInt() : fw;
            int cols = Math.max(1, size[0] / fw), frames = cols * Math.max(1, size[1] / fh);
            return new Anim((float) fw / size[0], (float) fh / size[1], cols, frames, a.has("frametime") ? Math.max(1, a.get("frametime").getAsInt()) : 1);
        });
    }

    private static int[] pngSize(ResourceLocation id) {
        Optional<Resource> r = Minecraft.getInstance().getResourceManager().getResource(id);
        if (r.isEmpty()) return null;
        try (InputStream in = r.get().open()) {
            byte[] h = in.readNBytes(24);
            return new int[] {(h[16] & 255) << 24 | (h[17] & 255) << 16 | (h[18] & 255) << 8 | h[19] & 255, (h[20] & 255) << 24 | (h[21] & 255) << 16 | (h[22] & 255) << 8 | h[23] & 255};
        } catch (java.io.IOException e) {
            return null;
        }
    }

    private static JsonObject json(ResourceLocation id) {
        ResourceManager rm = Minecraft.getInstance().getResourceManager();
        Optional<Resource> r = rm.getResource(id);
        if (r.isEmpty()) return null;
        try (InputStreamReader in = new InputStreamReader(r.get().open(), StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException | RuntimeException e) {
            LOG.warn("nu26 {} 를 읽지 못함", id, e);
            return null;
        }
    }

    private static float[][] hide() {
        if (hide == null) {
            JsonObject o = json(ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, "nu26/hide.json"));
            JsonArray a = o == null ? new JsonArray() : o.getAsJsonArray("ms_box");
            hide = new float[a.size()][];
            for (int i = 0; i < hide.length; i++) hide[i] = vec(a.get(i).getAsJsonArray());
        }
        return hide;
    }

    // ---------- 그리기 ----------
    /** ItemRenderer.render 앞에서 부른다. nu_blocks:model 이 있으면 그리고 true (바닐라 그리기를 건너뜀) */
    public static boolean render(ItemStack stack, ItemDisplayContext ctx, boolean left, PoseStack ps, MultiBufferSource buf, int light, int overlay) {
        ResourceLocation id = stack.get(GundamCreate.MODEL.get());
        if (id == null) return false;
        Node n = def(id);
        if (n == null) return false;      // 정의가 없으면 바닐라 그림 (종이 등)
        List<Leaf> leaves = new ArrayList<>(4);
        n.collect(new Eval(ctx, stack.get(GundamCreate.CMD.get())), leaves);
        if (ctx == ItemDisplayContext.GUI) Lighting.setupFor3DItems();      // 종이(평면 아이템) 대신 입체로 비춘다
        long time = Minecraft.getInstance().level != null ? Minecraft.getInstance().level.getGameTime() : 0;
        boolean world = ctx == ItemDisplayContext.NONE && !noHide;
        for (Leaf leaf : leaves) {
            Model m = leaf.model;
            ps.pushPose();
            float[] d = m.display.get(ctx.getSerializedName());
            if (d != null) {
                int s = left ? -1 : 1;
                ps.translate(s * d[0], d[1], d[2]);
                ps.mulPose(new org.joml.Quaternionf().rotationXYZ(d[3] * Mth.DEG_TO_RAD, s * d[4] * Mth.DEG_TO_RAD, s * d[5] * Mth.DEG_TO_RAD));
                ps.scale(d[6], d[7], d[8]);
            }
            ps.translate(-0.5F, -0.5F, -0.5F);
            draw(m, leaf.tints, ps.last(), buf, light, overlay, time, world);
            ps.popPose();
        }
        return true;
    }

    private static void draw(Model m, int[] tints, PoseStack.Pose pose, MultiBufferSource buf, int light, int overlay, long time, boolean world) {
        Matrix4f mat = pose.pose();
        float[][] box = world ? hide() : null;
        int page = -1;
        VertexConsumer vc = null;
        Anim an = null;
        float du = 0, dv = 0;
        for (int i = 0; i < m.count; i++) {
            int p = m.info[i * 3], ti = m.info[i * 3 + 1], em = m.info[i * 3 + 2];
            int color = ti >= 0 && ti < tints.length ? tints[ti] : -1;
            int l = em > 0 ? emit(light, em) : light;
            int o = i * 23;
            if (box != null && hidden(m.quads, o, color, l, mat, box)) continue;
            if (p != page) {
                page = p;
                vc = buf.getBuffer(RenderType.entityCutoutNoCull(m.textures[p]));
                an = m.anims[p];
                if (an != null) {
                    int fr = (int) (time / an.frametime % an.frames);
                    du = fr % an.cols * an.fw;
                    dv = fr / an.cols * an.fh;
                }
            }
            int argb = 0xFF000000 | color;
            for (int v = 0; v < 4; v++) {
                int k = o + v * 5;
                float u = m.quads[k + 3], w = m.quads[k + 4];
                if (an != null) {
                    u = du + u * an.fw;
                    w = dv + w * an.fh;
                }
                vc.addVertex(pose, m.quads[k], m.quads[k + 1], m.quads[k + 2]).setColor(argb).setUv(u, w).setOverlay(overlay).setLight(l)
                    .setNormal(pose, m.quads[o + 20], m.quads[o + 21], m.quads[o + 22]);
            }
        }
    }

    private static int emit(int light, int em) {      // 블록 빛을 light_emission 이상으로
        return LightTexture.pack(Math.max(LightTexture.block(light), em), LightTexture.sky(light));
    }

    /** 26.3 셰이더와 같은 조건 (꼭짓점 0 이나 2 가 상자 안이면 그 면을 뺀다: 셰이더의 flat 값은 삼각형 마지막 꼭짓점) */
    private static boolean hidden(float[] q, int o, int color, int light, Matrix4f mat, float[][] box) {
        if (light >>> 16 != 240 || ((light & 0xFFFF) != 32 && (light & 0xFFFF) != 240)) return false;
        int code = (color >> 16 & 7) + (color >> 8 & 7) * 8 + (color & 7) * 64;
        if (code >= box.length) return false;
        float[] b = box[code];
        for (int v = 0; v <= 2; v += 2) {
            mat.transformPosition(q[o + v * 5], q[o + v * 5 + 1], q[o + v * 5 + 2], V);
            if (b[0] > 0 && Math.sqrt(V.x * V.x + V.z * V.z) < b[0] && V.y > b[1] && V.y < b[2]) return true;
            if (b[0] < 0 && V.length() < -b[0]) return true;
        }
        return false;
    }
}
