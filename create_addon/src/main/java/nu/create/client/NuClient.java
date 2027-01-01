package nu.create.client;

import java.util.List;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.DyedItemColor;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.CalculateDetachedCameraDistanceEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RegisterColorHandlersEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.network.PacketDistributor;
import nu.create.GundamCreate;
import nu.create.NuGear;
import nu.create.NuKeys;

/** 클라이언트: 26.3 모델 그리기 준비, 조종석 화면 덮개, 카메라 거리, 조종 키, 진영 이름표 색 */
@Mod(value = GundamCreate.ID, dist = Dist.CLIENT)
public final class NuClient {
    private static final String CATEGORY = "key.categories." + GundamCreate.ID;
    /** 분리 유닛 키: 방향키, Page Up/Down, 오른쪽 Ctrl (설정 > 조작에서 바꿀 수 있음) */
    private static final List<KeyMapping> UNIT_KEYS = List.of(key("forward", 265), key("back", 264), key("left", 263), key("right", 262), key("up", 266), key("down", 267), key("fire", 345));
    private static int sent = -1;

    public NuClient(IEventBus bus) {
        bus.addListener((RegisterKeyMappingsEvent ev) -> UNIT_KEYS.forEach(ev::register));
        bus.addListener((RegisterClientReloadListenersEvent ev) -> ev.registerReloadListener((ResourceManagerReloadListener) rm -> Nu26.clear()));
        bus.addListener((RegisterColorHandlersEvent.Item ev) -> ev.register((stack, layer) -> layer == 1 ? DyedItemColor.getOrDefault(stack, -1) | 0xFF000000 : -1, GundamCreate.FACTION.get()));
        bus.addListener((RegisterGuiLayersEvent ev) -> ev.registerAbove(VanillaGuiLayers.CAMERA_OVERLAYS, ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, "overlay"), (g, dt) -> {
            Minecraft mc = Minecraft.getInstance();
            if (mc.player == null || !mc.options.getCameraType().isFirstPerson()) return;
            ResourceLocation o = overlay(mc.player);
            if (o == null) return;
            RenderSystem.disableDepthTest();      // 26.3 camera_overlay 와 같이 화면 전체에 (호박 덮개와 같은 방식)
            RenderSystem.depthMask(false);
            RenderSystem.enableBlend();
            g.setColor(1F, 1F, 1F, 1F);
            g.blit(o.withPath("textures/nu26/" + o.getPath() + ".png"), 0, 0, -90, 0F, 0F, g.guiWidth(), g.guiHeight(), g.guiWidth(), g.guiHeight());
            RenderSystem.disableBlend();
            RenderSystem.depthMask(true);
            RenderSystem.enableDepthTest();
        }));
        NeoForge.EVENT_BUS.addListener((CalculateDetachedCameraDistanceEvent ev) -> {
            if (ev.getCamera().getEntity() instanceof LivingEntity le && le.getAttributes().hasAttribute(GundamCreate.CAMERA_DISTANCE))
                ev.setDistance((float) le.getAttributeValue(GundamCreate.CAMERA_DISTANCE));
        });
        NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post ev) -> tick());
        NuSelfTest.init();
        bus.addListener((net.neoforged.neoforge.client.event.EntityRenderersEvent.RegisterRenderers ev) -> ev.registerEntityRenderer(nu.create.NuWild.TYPE.get(), WildMsRenderer::new));
        bus.addListener((net.neoforged.neoforge.client.event.RegisterMenuScreensEvent ev) -> ev.register(nu.create.NuMachines.MENU.get(), MachineScreen::new));
        bus.addListener((net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent ev) -> ev.registerItem(new net.neoforged.neoforge.client.extensions.common.IClientItemExtensions() {
            @Override
            public net.minecraft.client.model.HumanoidModel.ArmPose getArmPose(LivingEntity e, net.minecraft.world.InteractionHand hand, ItemStack stack) {
                return net.minecraft.client.model.HumanoidModel.ArmPose.CROSSBOW_HOLD;      // 두 손으로 겨눈다
            }
        }, NuGear.ITEMS.stream().map(d -> d.get()).filter(i -> NuGear.twoHanded(new ItemStack(i))).toArray(net.minecraft.world.item.Item[]::new)));
    }

    private static KeyMapping key(String name, int code) {
        return new KeyMapping("key." + GundamCreate.ID + "." + name, InputConstants.Type.KEYSYM, code, CATEGORY);
    }

    /** 26.3 에서는 왼손(equippable slot offhand)에 낀 것만 덮개를 보인다 */
    private static ResourceLocation overlay(LocalPlayer p) {
        for (EquipmentSlot s : new EquipmentSlot[] {EquipmentSlot.OFFHAND, EquipmentSlot.HEAD}) {
            ItemStack st = p.getItemBySlot(s);
            ResourceLocation o = st.get(GundamCreate.OVERLAY.get());
            if (o != null) return o;
        }
        return null;
    }

    private static final double LIFT = 0.16, CLIMB = 0.55, PUSH = 0.14, DASH = 1.15;

    /** 제트팩 비행 (26.3 판 GearClient 와 같은 값): 점프 유지 = 상승, 공중에서 달리기 + 앞 = 보는 쪽으로 빠르게, 웅크리기 = 천천히 내려옴 */
    private static void jetpack(Minecraft mc) {
        LocalPlayer p = mc.player;
        if (p == null || mc.isPaused() || !NuGear.wearsJetpack(p) || p.getAbilities().flying || p.isPassenger() || p.isFallFlying()) return;
        boolean jump = p.input.jumping, fwd = p.input.up, sprint = mc.options.keySprint.isDown() || p.isSprinting(), air = !p.onGround();
        net.minecraft.world.phys.Vec3 v = p.getDeltaMovement();
        if (jump) v = new net.minecraft.world.phys.Vec3(v.x, Math.min(CLIMB, Math.max(v.y, -0.2) + LIFT), v.z);
        if (air && fwd && sprint) {
            net.minecraft.world.phys.Vec3 look = p.getLookAngle();
            v = v.add(look.scale(PUSH));
            double h = Math.hypot(v.x, v.z);
            if (h > DASH) v = new net.minecraft.world.phys.Vec3(v.x / h * DASH, v.y, v.z / h * DASH);
            if (!jump) v = new net.minecraft.world.phys.Vec3(v.x, Math.max(v.y, look.y * DASH * 0.8 - 0.02), v.z);
        } else if (air && p.input.shiftKeyDown) v = new net.minecraft.world.phys.Vec3(v.x, Math.max(v.y, -0.35), v.z);
        p.setDeltaMovement(v);
        if (jump || (air && fwd && p.isSprinting())) p.resetFallDistance();
    }

    private static void tick() {
        Minecraft mc = Minecraft.getInstance();
        NuAutoJoin.tick(mc);
        jetpack(mc);
        if (mc.player == null || mc.getConnection() == null || !mc.getConnection().hasChannel(NuKeys.Keys.TYPE)) {
            sent = -1;
            return;
        }
        int bits = 0;
        for (int i = 0; i < UNIT_KEYS.size(); i++) if (UNIT_KEYS.get(i).isDown()) bits |= 1 << i;
        var o = mc.options;
        if (o.keyUp.isDown()) bits |= NuKeys.FORWARD;
        if (o.keyDown.isDown()) bits |= NuKeys.BACKWARD;
        if (o.keyLeft.isDown()) bits |= NuKeys.LEFT;
        if (o.keyRight.isDown()) bits |= NuKeys.RIGHT;
        if (o.keyJump.isDown()) bits |= NuKeys.JUMP;
        if (o.keyShift.isDown()) bits |= NuKeys.SNEAK;
        if (o.keySprint.isDown()) bits |= NuKeys.SPRINT;
        if (bits != sent) PacketDistributor.sendToServer(new NuKeys.Keys(sent = bits));
    }
}
