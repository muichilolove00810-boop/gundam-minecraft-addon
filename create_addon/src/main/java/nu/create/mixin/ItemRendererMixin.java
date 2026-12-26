package nu.create.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import nu.create.client.Nu26;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** nu_blocks:model 이 있는 아이템은 26.3 모델로 그린다 (기체 부품 아이템 디스플레이, 조종석, 손에 든 것, 인벤토리) */
@Mixin(ItemRenderer.class)
abstract class ItemRendererMixin {
    @Inject(method = "render(Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/world/item/ItemDisplayContext;ZLcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/MultiBufferSource;IILnet/minecraft/client/resources/model/BakedModel;)V",
        at = @At("HEAD"), cancellable = true)
    private void nu$render(ItemStack stack, ItemDisplayContext ctx, boolean left, PoseStack ps, MultiBufferSource buf, int light, int overlay, BakedModel model, CallbackInfo ci) {
        if (!stack.isEmpty() && Nu26.render(stack, ctx, left, ps, buf, light, overlay)) ci.cancel();
    }
}
