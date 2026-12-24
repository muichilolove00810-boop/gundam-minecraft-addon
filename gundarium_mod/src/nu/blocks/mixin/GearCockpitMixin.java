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
    }
}
