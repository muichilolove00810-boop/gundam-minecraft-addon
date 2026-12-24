package nu.blocks.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.FirstPersonHandsAndItemsRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.state.level.FirstPersonHandsAndItemsRenderState;
import net.minecraft.client.renderer.state.level.PlayerRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.component.DataComponents;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 기체에 타고 1인칭이면: 손에 든 것 대신 내 스킨의 두 팔이 조종간 두 개를 잡는다.
 *  왼쪽 조종간은 이동 (앞뒤·좌우), 오른쪽은 오르내리기와 달리기를 따라 기울어진다. */
@Mixin(FirstPersonHandsAndItemsRenderer.class)
public abstract class GearCockpitMixin {
    @Shadow
    private void renderPlayerHand(PoseStack pose, SubmitNodeCollector out, int light, HumanoidArm arm, PlayerRenderState player) {}

    @Unique private ItemStackRenderState nu$stick;
    @Unique private ItemStack nu$stack;
    @Unique private float nu$f, nu$s, nu$u, nu$r;
    // 자리 값: 조종간 밑동 x,y,z, 크기, 팔 들기, 손 높이, 팔 벌림, 팔 좌우 부호 (점검 때만 -Dnu.ck 로 | 나눠 여러 개, 경험치 레벨로 고른다)
    @Unique private static final float[][] NU$CK = nu$parse(System.getProperty("nu.ck", "0.32,-0.62,-0.8,0.4,-69,-0.3,0,-0.9,0.17,0.15"));

    @Unique private static final boolean NU$DBG = Boolean.getBoolean("nu.gear.debug");

    @Unique
    private static float[][] nu$parse(String s) {
        String[] vs = s.split("\\|"); float[][] r = new float[vs.length][];
        for (int i = 0; i < vs.length; i++) {
            String[] p = vs[i].split(","); r[i] = new float[p.length];
            for (int k = 0; k < p.length; k++) r[i][k] = Float.parseFloat(p[k].trim());
        }
        return r;
    }

    @Inject(method = "submitHandsWithItems", at = @At("HEAD"), cancellable = true)
    private void nu$cockpit(float partial, PoseStack pose, SubmitNodeCollector out, PlayerRenderState player, FirstPersonHandsAndItemsRenderState state, CallbackInfo ci) {
        Minecraft mc = Minecraft.getInstance(); LocalPlayer p = mc.player;
        if (p == null || !(p.getVehicle() instanceof Display.ItemDisplay) || player.avatarRenderState == null) return;
        ci.cancel();
        if (nu$stack == null) {
            nu$stick = new ItemStackRenderState();
            nu$stack = new ItemStack(Items.STICK);
            nu$stack.set(DataComponents.ITEM_MODEL, Identifier.fromNamespaceAndPath("nu_blocks", "cockpit_stick"));
        }
        float[] c = NU$CK[NU$CK.length == 1 ? 0 : p.experienceLevel % NU$CK.length];
        var o = mc.options;      // 탄 동안에는 이동 입력이 기체로 가므로 키 상태를 바로 읽는다
        float k = 0.3F;      // 손을 부드럽게 따라가게
        nu$f += ((o.keyUp.isDown() ? 1 : 0) - (o.keyDown.isDown() ? 1 : 0) - nu$f) * k;
        nu$s += ((o.keyRight.isDown() ? 1 : 0) - (o.keyLeft.isDown() ? 1 : 0) - nu$s) * k;
        var v = p.getVehicle(); float dy = (float) (v.getY() - v.yo);      // 기체가 점프 키를 먼저 가져가므로 오르내리는 속도도 본다
        nu$u += (Math.max(-1F, Math.min(1F, (o.keyJump.isDown() ? 1 : 0) - (o.keyShift.isDown() ? 1 : 0) + dy * 4F)) - nu$u) * k;
        nu$r += ((o.keySprint.isDown() ? 1 : 0) - nu$r) * k;
        if (NU$DBG && p.tickCount % 20 == 0 && partial < 0.2F) System.out.println("ZT stick " + nu$f + " " + nu$s + " " + nu$u + " " + nu$r);
        int light = player.avatarRenderState.lightCoords;
        mc.getItemModelResolver().updateForLiving(nu$stick, nu$stack, ItemDisplayContext.NONE, p);
        for (HumanoidArm arm : HumanoidArm.values()) {
            float s = arm == HumanoidArm.RIGHT ? -1 : 1;      // 이 자리의 x 는 화면과 반대
            pose.pushPose();
            pose.translate(s * c[0], c[1], c[2]);
            if (arm == HumanoidArm.LEFT) {      // 왼손: 이동
                pose.rotateDegrees(Axis.XP, 18F * nu$f);      // 앞으로 밀기 (돌리는 방향은 게임에서 확인)
                pose.rotateDegrees(Axis.ZP, 15F * nu$s);
            } else {      // 오른손: 위로 당기면 오르고, 달리면 앞으로 민다
                pose.rotateDegrees(Axis.XP, 16F * nu$u - 14F * nu$r);
            }
            pose.pushPose();
            pose.scale(c[3], c[3], c[3]);
            pose.translate(0, 0.5F, 0);
            nu$stick.submit(pose, out, light, OverlayTexture.NO_OVERLAY, 0);
            pose.popPose();
            pose.translate(0, 0.75F * c[3] - c[8], c[9]);      // 손잡이 가운데 (손 높이 맞춤)
            pose.rotateDegrees(Axis.ZP, s * c[6]);
            pose.rotateDegrees(Axis.XP, c[4]);
            pose.translate(s * c[7] * 0.375F, c[5], 0);      // 팔 모형은 손이 -y 쪽 끝
            renderPlayerHand(pose, out, light, arm, player);
            pose.popPose();
        }
        nu$mechArm(mc, p, pose, out, light, partial);
    }

    @Unique private java.util.Map<String, ItemStackRenderState> nu$parts;      // 믹스인 필드 초기값은 안 들어가서 처음 쓸 때 만든다
    @Unique private static final java.util.Map<String, float[][]> NU$ARM = java.util.Map.of(      // 무기마다: 기체 손이 올 자리 x,y,z, 크기, 무기 방향 좌우·위아래·굴림 (도)
        "rifle", nu$parse(System.getProperty("nu.ckarm.rifle", "0.62,-0.32,-1.3,0.15,200,0,0")),
        "bazooka", nu$parse(System.getProperty("nu.ckarm.bazooka", "0.62,-0.32,-1.3,0.15,20,0,0")),
        "saber", nu$parse(System.getProperty("nu.ckarm.saber", "0.62,-0.32,-1.3,0.15,180,0,0")));      // 기체 손이 올 자리 x,y,z, 크기, 팔꿈치->손 방향 좌우·위아래, 팔뚝 축 굴림 (도)

    /** 기체가 든 무기와 그 팔뚝: 기체가 실제로 겨누는 각도 그대로, 크기만 줄여 조종석 화면 오른쪽 아래에 (내 손과 함께 보이게) */
    @Unique
    private void nu$mechArm(Minecraft mc, LocalPlayer p, PoseStack pose, SubmitNodeCollector out, int light, float partial) {
        Identifier hm = p.getMainHandItem().get(DataComponents.ITEM_MODEL);
        if (hm == null) return;
        String path = hm.getPath(); int k = path.lastIndexOf('/');
        if (k < 0) return;
        String pre = hm.getNamespace() + ":" + path.substring(0, k + 1), w = path.substring(k + 1);
        java.util.List<String> want = switch (w) {
            case "rifle", "bazooka" -> java.util.List.of("farmr", w);
            case "saber" -> java.util.List.of("farmr", "saber", "blade");
            default -> java.util.List.of();
        };
        if (want.isEmpty()) return;
        var v = p.getVehicle(); java.util.Map<String, Display.ItemDisplay> found = new java.util.HashMap<>(); java.util.Map<String, Double> near = new java.util.HashMap<>();
        for (Display.ItemDisplay e : p.level().getEntitiesOfClass(Display.ItemDisplay.class, v.getBoundingBox().inflate(40))) {
            Identifier m = e.getSlot(0).get().get(DataComponents.ITEM_MODEL);
            if (m == null || !m.toString().startsWith(pre)) continue;
            String part = m.toString().substring(pre.length()); double d = e.distanceToSqr(v);
            if (want.contains(part) && (!near.containsKey(part) || d < near.get(part))) { found.put(part, e); near.put(part, d); }
        }
        if (NU$DBG && p.tickCount % 20 == 0 && partial < 0.2F) System.out.println("ZT armfind " + pre + " " + w + " " + found.keySet());
        if (!found.containsKey("farmr")) return;
        net.minecraft.world.phys.Vec3 o = v.getPosition(partial); float[][] aa = NU$ARM.get(w); float[] a = aa[aa.length == 1 ? 0 : p.experienceLevel % aa.length];
        org.joml.Matrix4f wf = nu$world(found.get("farmr"), o, partial), inv = new org.joml.Matrix4f(wf).invert(); org.joml.Vector3f fs = wf.getScale(new org.joml.Vector3f());      // 표시 크기는 되돌린다      // 팔뚝 기준: 무기와의 상대 위치·각도만 기체에서 가져온다
        // 무기 방향을 고정한다 (손목 각도는 기체 자세마다 바뀌므로): 무기 회전 = 정한 회전, 팔뚝은 무기와의 상대 위치·각도 그대로 따라온다. 손(무기 원점)을 정한 자리에
        Display.ItemDisplay wd = found.get(want.get(1)); if (wd == null) return;
        org.joml.Matrix4f M = new org.joml.Matrix4f(inv).mul(nu$world(wd, o, partial));      // 팔뚝 좌표의 무기 (크기 되돌리기 전)
        final float r = (float) (Math.PI / 180);
        org.joml.Quaternionf q = new org.joml.Quaternionf().rotationYXZ(a[4] * r, a[5] * r, (a.length > 6 ? a[6] : 0) * r).mul(M.getNormalizedRotation(new org.joml.Quaternionf()).conjugate());
        org.joml.Vector3f off = q.transform(M.transformPosition(new org.joml.Vector3f()).mul(fs)).mul(a[3]);
        if (NU$DBG && p.tickCount % 20 == 0 && partial < 0.2F) System.out.println("ZT arm " + found.keySet() + " fs=" + fs + " off=" + off);
        for (String part : want) {
            Display.ItemDisplay e = found.get(part); if (e == null) continue;
            var irs = e.itemRenderState(); if (irs == null || irs.itemStack().isEmpty()) continue;
            org.joml.Matrix4f W = nu$world(e, o, partial);
            if (W.getScale(new org.joml.Vector3f()).length() < 1e-3F) continue;      // 숨긴 무기 (크기 0)
            ItemStack cp = irs.itemStack().copy(); cp.remove(DataComponents.CUSTOM_MODEL_DATA);      // 셰이더 숨김 표식(색) 없이 원래 색으로
            if (nu$parts == null) nu$parts = new java.util.HashMap<>();
            ItemStackRenderState rs = nu$parts.computeIfAbsent(part, z -> new ItemStackRenderState());
            mc.getItemModelResolver().updateForNonLiving(rs, cp, irs.itemTransform(), e);
            pose.pushPose();
            pose.translate(a[0] - off.x, a[1] - off.y, a[2] - off.z); pose.scale(a[3], a[3], a[3]); pose.rotate(q); pose.scale(fs.x, fs.y, fs.z);
            pose.mulPose(new org.joml.Matrix4f(inv).mul(W)); pose.rotate(Axis.YP, (float) Math.PI);
            rs.submit(pose, out, light, OverlayTexture.NO_OVERLAY, 0);
            pose.popPose();
        }
    }

    @Unique
    private static org.joml.Matrix4f nu$world(Display.ItemDisplay e, net.minecraft.world.phys.Vec3 o, float pt) {      // 표시 엔티티를 그리는 변환 (DisplayRenderer 와 같게), 기체 기준 좌표
        net.minecraft.world.phys.Vec3 q = e.getPosition(pt).subtract(o); final float r = (float) (Math.PI / 180);
        org.joml.Matrix4f m = new org.joml.Matrix4f().translation((float) q.x, (float) q.y, (float) q.z).rotate(new org.joml.Quaternionf().rotationYXZ(-e.getYRot() * r, e.getXRot() * r, 0));
        var st = e.renderState(); if (st != null) m.mul(st.transformation().get(pt).getMatrix());
        return m;
    }
}
