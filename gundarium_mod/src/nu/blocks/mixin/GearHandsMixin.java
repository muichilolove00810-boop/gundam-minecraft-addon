package nu.blocks.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.FirstPersonHandsAndItemsRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.state.level.FirstPersonHandsAndItemsRenderState;
import net.minecraft.client.renderer.state.level.PlayerRenderState;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;
import nu.blocks.Gear;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 1인칭: 총을 들고 있으면 내 스킨의 두 팔을 함께 그린다. 오른손은 손잡이, 왼손은 총열 아래 */
@Mixin(FirstPersonHandsAndItemsRenderer.class)
public abstract class GearHandsMixin {
    @Shadow
    private void renderPlayerArm(PoseStack pose, SubmitNodeCollector out, int light, float equip, float swing, HumanoidArm arm, PlayerRenderState player) {}

    @Inject(method = "submitArmWithItem", at = @At("TAIL"))
    private void nu$gearHands(PlayerRenderState player, FirstPersonHandsAndItemsRenderState state, float a, float b, InteractionHand hand, float swing, ItemStack stack, float equip,
        PoseStack pose, SubmitNodeCollector out, int light, CallbackInfo ci) {
        if (hand != InteractionHand.MAIN_HAND || !Gear.twoHanded(stack)) return;
        for (HumanoidArm arm : HumanoidArm.values()) {
            pose.pushPose();
            if (arm == HumanoidArm.RIGHT) pose.translate(-0.03F, -0.04F, 0.12F);      // 손잡이 아래로
            else {
                pose.translate(0.86F, -0.02F, -0.25F);      // 왼팔을 가운데로 당겨 총열을 받친다
                pose.rotateDegrees(Axis.YP, -22.0F);
            }
            renderPlayerArm(pose, out, light, equip, swing, arm, player);
            pose.popPose();
        }
    }
}
