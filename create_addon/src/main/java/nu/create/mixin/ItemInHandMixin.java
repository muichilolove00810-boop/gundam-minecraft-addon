package nu.create.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.ItemInHandRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import nu.create.GundamCreate;
import nu.create.NuGear;
import nu.create.client.Nu26;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * 1인칭 (26.3 판 GearCockpitMixin·GearHandsMixin 과 같은 값):
 * 기체에 타고 있으면 손에 든 것 대신 내 스킨의 두 팔이 조종간 두 개를 잡는다 (왼쪽 = 이동, 오른쪽 = 오르내리기·달리기를 따라 기울어짐),
 * 그리고 기체가 든 무기와 그 팔뚝을 줄여 화면 오른쪽 아래에. 두 손 총을 들면 두 팔을 함께 그린다.
 */
@Mixin(ItemInHandRenderer.class)
public abstract class ItemInHandMixin {
    @Shadow
    private void renderPlayerArm(PoseStack pose, MultiBufferSource buffer, int light, float equip, float swing, HumanoidArm arm) {}

    @Unique private ItemStack nu$stack;
    @Unique private float nu$f, nu$s, nu$u, nu$r;
    // 자리 값: 조종간 밑동 x,y,z, 크기, 팔 들기, 손 높이, 팔 벌림, 팔 좌우 부호, 손잡이 높이, 손잡이 앞뒤 (점검 때만 -Dnu.ck 로 | 나눠 여러 개, 경험치 레벨로 고른다)
    @Unique private static final float[][] NU$CK = nu$parse(System.getProperty("nu.ck", "0.32,-0.62,-0.8,0.4,-69,-0.3,0,-0.9,0.17,0.15"));
    // 무기마다: 기체 손이 올 자리 x,y,z, 크기, 무기 방향 좌우·위아래·굴림 (도)
    @Unique private static final java.util.Map<String, float[][]> NU$ARM = java.util.Map.of(
        "rifle", nu$parse(System.getProperty("nu.ckarm.rifle", "0.62,-0.32,-1.3,0.15,200,0,0")),
        "bazooka", nu$parse(System.getProperty("nu.ckarm.bazooka", "0.62,-0.32,-1.3,0.15,20,0,0")),
        "saber", nu$parse(System.getProperty("nu.ckarm.saber", "0.62,-0.32,-1.3,0.15,180,0,0")));

    @Unique
    private static float[][] nu$parse(String s) {
        String[] vs = s.split("\\|");
        float[][] r = new float[vs.length][];
        for (int i = 0; i < vs.length; i++) {
            String[] p = vs[i].split(",");
            r[i] = new float[p.length];
            for (int k = 0; k < p.length; k++) r[i][k] = Float.parseFloat(p[k].trim());
        }
        return r;
    }

    @Inject(method = "renderHandsWithItems", at = @At("HEAD"), cancellable = true)
    private void nu$cockpit(float partial, PoseStack pose, MultiBufferSource.BufferSource buffer, LocalPlayer p, int light, CallbackInfo ci) {
        if (!(p.getVehicle() instanceof Display.ItemDisplay)) return;
        ci.cancel();
        Minecraft mc = Minecraft.getInstance();
        // 바닐라와 같은 흔들림
        pose.mulPose(Axis.XP.rotationDegrees((p.getViewXRot(partial) - Mth.lerp(partial, p.xBobO, p.xBob)) * 0.1F));
        pose.mulPose(Axis.YP.rotationDegrees((p.getViewYRot(partial) - Mth.lerp(partial, p.yBobO, p.yBob)) * 0.1F));
        if (nu$stack == null) {
            nu$stack = new ItemStack(Items.STICK);
            nu$stack.set(GundamCreate.MODEL.get(), ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, "cockpit_stick"));
        }
        float[] c = NU$CK[NU$CK.length == 1 ? 0 : p.experienceLevel % NU$CK.length];
        var o = mc.options;      // 탄 동안에는 이동 입력이 기체로 가므로 키 상태를 바로 읽는다
        float k = 0.3F;
        nu$f += ((o.keyUp.isDown() ? 1 : 0) - (o.keyDown.isDown() ? 1 : 0) - nu$f) * k;
        nu$s += ((o.keyRight.isDown() ? 1 : 0) - (o.keyLeft.isDown() ? 1 : 0) - nu$s) * k;
        var v = p.getVehicle();
        float dy = (float) (v.getY() - v.yo);
        nu$u += (Math.max(-1F, Math.min(1F, (o.keyJump.isDown() ? 1 : 0) - (o.keyShift.isDown() ? 1 : 0) + dy * 4F)) - nu$u) * k;
        nu$r += ((o.keySprint.isDown() ? 1 : 0) - nu$r) * k;
        PlayerRenderer pr = (PlayerRenderer) mc.getEntityRenderDispatcher().getRenderer(p);
        Nu26.noHide = true;      // 1인칭 숨김 표식은 기체 몸에만 (여기는 화면 앞이라 모두 숨겨질 수 있다)
        try {
            for (HumanoidArm arm : HumanoidArm.values()) {
                float s = arm == HumanoidArm.RIGHT ? -1 : 1;      // 이 자리의 x 는 화면과 반대
                pose.pushPose();
                pose.translate(s * c[0], c[1], c[2]);
                if (arm == HumanoidArm.LEFT) {      // 왼손: 이동
                    pose.mulPose(Axis.XP.rotationDegrees(18F * nu$f));
                    pose.mulPose(Axis.ZP.rotationDegrees(15F * nu$s));
                } else pose.mulPose(Axis.XP.rotationDegrees(16F * nu$u - 14F * nu$r));      // 오른손: 위로 당기면 오르고, 달리면 앞으로 민다
                pose.pushPose();
                pose.scale(c[3], c[3], c[3]);
                pose.translate(0, 0.5F, 0);
                mc.getItemRenderer().renderStatic(nu$stack, net.minecraft.world.item.ItemDisplayContext.NONE, light, OverlayTexture.NO_OVERLAY, pose, buffer, p.level(), 0);
                pose.popPose();
                pose.translate(0, 0.75F * c[3] - c[8], c[9]);      // 손잡이 가운데
                pose.mulPose(Axis.ZP.rotationDegrees(s * c[6]));
                pose.mulPose(Axis.XP.rotationDegrees(c[4]));
                pose.translate(s * c[7] * 0.375F, c[5], 0);      // 팔 모형은 손이 -y 쪽 끝
                nu$hand(pr, pose, buffer, light, p, arm);
                pose.popPose();
            }
            nu$mechArm(mc, p, pose, buffer, light, partial);
        } finally {
            Nu26.noHide = false;
        }
        buffer.endBatch();
    }

    /** 26.3 의 팔 그리기와 같게: 기본 자세로 되돌리고 살짝만 벌린다 (1.21.1 renderRightHand 는 탄 자세·든 물건 자세가 섞여 팔이 선다) */
    @Unique
    private static void nu$hand(PlayerRenderer pr, PoseStack pose, MultiBufferSource buffer, int light, LocalPlayer p, HumanoidArm arm) {
        var m = pr.getModel();
        boolean right = arm == HumanoidArm.RIGHT;
        net.minecraft.client.model.geom.ModelPart a = right ? m.rightArm : m.leftArm, sl = right ? m.rightSleeve : m.leftSleeve;
        a.resetPose();
        sl.resetPose();
        a.visible = true;
        sl.visible = p.isModelPartShown(right ? net.minecraft.world.entity.player.PlayerModelPart.RIGHT_SLEEVE : net.minecraft.world.entity.player.PlayerModelPart.LEFT_SLEEVE);
        a.zRot = right ? 0.1F : -0.1F;
        sl.zRot = a.zRot;
        ResourceLocation tex = p.getSkin().texture();
        a.render(pose, buffer.getBuffer(net.minecraft.client.renderer.RenderType.entityTranslucent(tex)), light, OverlayTexture.NO_OVERLAY);
        if (sl.visible) sl.render(pose, buffer.getBuffer(net.minecraft.client.renderer.RenderType.entityTranslucent(tex)), light, OverlayTexture.NO_OVERLAY);
    }

    /** 기체가 든 무기와 그 팔뚝: 기체가 실제로 겨누는 각도 그대로, 크기만 줄여 조종석 화면 오른쪽 아래에 */
    @Unique
    private void nu$mechArm(Minecraft mc, LocalPlayer p, PoseStack pose, MultiBufferSource buffer, int light, float partial) {
        ResourceLocation hm = p.getMainHandItem().get(GundamCreate.MODEL.get());
        if (hm == null) return;
        String path = hm.getPath();
        int k = path.lastIndexOf('/');
        if (k < 0) return;
        String pre = hm.getNamespace() + ":" + path.substring(0, k + 1), w = path.substring(k + 1);
        java.util.List<String> want = switch (w) {
            case "rifle", "bazooka" -> java.util.List.of("farmr", w);
            case "saber" -> java.util.List.of("farmr", "saber", "blade");
            default -> java.util.List.of();
        };
        if (want.isEmpty()) return;
        var v = p.getVehicle();
        java.util.Map<String, Display.ItemDisplay> found = new java.util.HashMap<>();
        java.util.Map<String, Double> near = new java.util.HashMap<>();
        for (Display.ItemDisplay e : p.level().getEntitiesOfClass(Display.ItemDisplay.class, v.getBoundingBox().inflate(40))) {
            ResourceLocation m = e.itemRenderState() == null ? null : e.itemRenderState().itemStack().get(GundamCreate.MODEL.get());
            if (m == null || !m.toString().startsWith(pre)) continue;
            String part = m.toString().substring(pre.length());
            double d = e.distanceToSqr(v);
            if (want.contains(part) && (!near.containsKey(part) || d < near.get(part))) {
                found.put(part, e);
                near.put(part, d);
            }
        }
        if (!found.containsKey("farmr")) return;
        net.minecraft.world.phys.Vec3 o = v.getPosition(partial);
        float[][] aa = NU$ARM.get(w);
        float[] a = aa[aa.length == 1 ? 0 : p.experienceLevel % aa.length];
        org.joml.Matrix4f wf = nu$world(found.get("farmr"), o, partial), inv = new org.joml.Matrix4f(wf).invert();
        org.joml.Vector3f fs = wf.getScale(new org.joml.Vector3f());
        Display.ItemDisplay wd = found.get(want.get(1));
        if (wd == null) return;
        org.joml.Matrix4f M = new org.joml.Matrix4f(inv).mul(nu$world(wd, o, partial));      // 팔뚝 좌표의 무기
        final float r = (float) (Math.PI / 180);
        org.joml.Quaternionf q = new org.joml.Quaternionf().rotationYXZ(a[4] * r, a[5] * r, (a.length > 6 ? a[6] : 0) * r).mul(M.getNormalizedRotation(new org.joml.Quaternionf()).conjugate());
        org.joml.Vector3f off = q.transform(M.transformPosition(new org.joml.Vector3f()).mul(fs)).mul(a[3]);
        for (String part : want) {
            Display.ItemDisplay e = found.get(part);
            if (e == null) continue;
            var irs = e.itemRenderState();
            if (irs == null || irs.itemStack().isEmpty()) continue;
            org.joml.Matrix4f W = nu$world(e, o, partial);
            if (W.getScale(new org.joml.Vector3f()).length() < 1e-3F) continue;      // 숨긴 무기 (크기 0)
            ItemStack cp = irs.itemStack().copy();
            cp.remove(GundamCreate.CMD.get());      // 숨김 표식(색) 없이 원래 색으로 (26.3 판과 같이)
            pose.pushPose();
            pose.translate(a[0] - off.x, a[1] - off.y, a[2] - off.z);
            pose.scale(a[3], a[3], a[3]);
            pose.mulPose(q);
            pose.scale(fs.x, fs.y, fs.z);
            pose.mulPose(new org.joml.Matrix4f(inv).mul(W));
            pose.mulPose(Axis.YP.rotation((float) Math.PI));
            mc.getItemRenderer().renderStatic(cp, irs.itemTransform(), light, OverlayTexture.NO_OVERLAY, pose, buffer, p.level(), 0);
            pose.popPose();
        }
    }

    @Unique
    private static org.joml.Matrix4f nu$world(Display.ItemDisplay e, net.minecraft.world.phys.Vec3 o, float pt) {      // 표시 엔티티를 그리는 변환 (DisplayRenderer 와 같게), 기체 기준 좌표
        net.minecraft.world.phys.Vec3 q = e.getPosition(pt).subtract(o);
        final float r = (float) (Math.PI / 180);
        org.joml.Matrix4f m = new org.joml.Matrix4f().translation((float) q.x, (float) q.y, (float) q.z).rotate(new org.joml.Quaternionf().rotationYXZ(-e.getYRot() * r, e.getXRot() * r, 0));
        var st = e.renderState();
        if (st != null) m.mul(st.transformation().get(pt).getMatrix());
        return m;
    }

    /** 두 손 총: 오른손은 손잡이, 왼손은 총열 아래 */
    @Inject(method = "renderArmWithItem", at = @At("TAIL"))
    private void nu$gearHands(AbstractClientPlayer player, float partial, float pitch, InteractionHand hand, float swing, ItemStack stack, float equip,
                              PoseStack pose, MultiBufferSource buffer, int light, CallbackInfo ci) {
        if (hand != InteractionHand.MAIN_HAND || !NuGear.twoHanded(stack)) return;
        for (HumanoidArm arm : HumanoidArm.values()) {
            pose.pushPose();
            if (arm == HumanoidArm.RIGHT) pose.translate(-0.03F, -0.04F, 0.12F);
            else {
                pose.translate(0.86F, -0.02F, -0.25F);
                pose.mulPose(Axis.YP.rotationDegrees(-22.0F));
            }
            renderPlayerArm(pose, buffer, light, equip, swing, arm);
            pose.popPose();
        }
    }
}
