package nu.create.client;

import java.util.HashMap;
import java.util.Map;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import nu.create.GundamCreate;
import nu.create.WildMs;
import org.joml.Matrix4f;
import org.joml.Quaternionf;

/** 무인 MS: 탈 수 있는 기체와 같은 부품 모델을 아이템 디스플레이처럼 (부품 변형 -> 180도 돌려 아이템 그리기) 그린다 */
public class WildMsRenderer extends EntityRenderer<WildMs> {
    private static final Map<ResourceLocation, ItemStack> STACKS = new HashMap<>();

    public WildMsRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
        shadowRadius = 2.5F;
    }

    private static ItemStack stack(ResourceLocation model) {
        return STACKS.computeIfAbsent(model, m -> {
            ItemStack s = new ItemStack(Items.PAPER);
            s.set(GundamCreate.MODEL.get(), m);
            return s;
        });
    }

    @Override
    public void render(WildMs e, float yaw, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        WildMs.Unit u = e.unit();
        ps.pushPose();
        float ry = Mth.rotLerp(pt, e.yRotO, e.getYRot());
        float t = e.tickCount + pt;
        ps.translate(0, u.seat() + Mth.sin(t * 0.12F) * 0.12F, 0);      // 떠 있는 느낌으로 살짝 오르내림
        ps.mulPose(Axis.YP.rotationDegrees(-ry));
        if (e.deathTime > 0) {      // 쓰러질 때 뒤로 넘어간다 (발 쪽을 축으로)
            float k = Math.min((e.deathTime + pt) / 20F, 1F);
            ps.translate(0, -u.seat(), 0);
            ps.mulPose(Axis.XP.rotationDegrees(-k * 80F));
            ps.translate(0, u.seat(), 0);
        }
        int lit = LightTexture.pack(Math.max(3, LightTexture.block(light)), 15);
        int overlay = OverlayTexture.pack(0, e.hurtTime > 0 || e.deathTime > 0);
        for (WildMs.Part p : u.parts()) {
            ps.pushPose();
            ps.mulPose(new Matrix4f().translation(p.t()[0], p.t()[1], p.t()[2]).rotate(new Quaternionf(p.q()[0], p.q()[1], p.q()[2], p.q()[3])).scale(p.s()));
            ps.mulPose(Axis.YP.rotation((float) Math.PI));
            Minecraft.getInstance().getItemRenderer().renderStatic(stack(p.model()), ItemDisplayContext.NONE, lit, overlay, ps, buf, e.level(), 0);
            ps.popPose();
        }
        ps.popPose();
        super.render(e, yaw, pt, ps, buf, light);
    }

    @Override
    public ResourceLocation getTextureLocation(WildMs e) {
        return InventoryMenu.BLOCK_ATLAS;
    }
}
