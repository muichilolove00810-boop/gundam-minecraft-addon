package nu.create;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.Iterator;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.ShieldItem;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tiers;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.joml.Vector3f;

/**
 * 플레이어가 직접 쓰는 소형 무장 (26.3 판 nu.blocks.Gear 와 같은 수치): 빔 라이플, 빔 매그넘, 바주카, 빔 사벨, 히트 호크, 실드, 제트팩.
 * 모양은 26.3 모델 그대로 (nu_blocks:model 기본값 -> Nu26 가 그린다). 제트팩 키 입력은 NuKeys 가 받은 비트로.
 */
public final class NuGear {
    private NuGear() {}

    public static final List<DeferredItem<? extends Item>> ITEMS = new ArrayList<>();
    static DeferredItem<ArmorItem> JETPACK;
    private static final List<Shell> SHELLS = new ArrayList<>();
    private static final DeferredRegister<ArmorMaterial> MATERIALS = DeferredRegister.create(Registries.ARMOR_MATERIAL, GundamCreate.ID);
    private static final DeferredHolder<ArmorMaterial, ArmorMaterial> JET = MATERIALS.register("jetpack", () -> {
        EnumMap<ArmorItem.Type, Integer> def = new EnumMap<>(ArmorItem.Type.class);
        for (ArmorItem.Type t : ArmorItem.Type.values()) def.put(t, 0);
        return new ArmorMaterial(def, 0, SoundEvents.ARMOR_EQUIP_IRON, () -> Ingredient.EMPTY,
            List.of(new ArmorMaterial.Layer(ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, "jetpack"))), 0F, 0F);
    });

    private static SoundEvent sound(String name) {
        return SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath("nu", name));
    }

    private static ItemLore lore(String... lines) {
        List<Component> out = new ArrayList<>();
        for (String l : lines) out.add(Component.literal(l).withStyle(s -> s.withItalic(false).withColor(ChatFormatting.GRAY)));
        return new ItemLore(out);
    }

    private static Item.Properties base(String id, Rarity r, ItemLore lore) {
        return new Item.Properties().rarity(r).component(DataComponents.LORE, lore)
            .component(GundamCreate.MODEL.get(), ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, id));
    }

    /** 빔 총: 눈에서 보는 쪽으로 바로 맞는다. pierce = 꿰뚫는 수 */
    static class BeamGun extends Item {
        final float damage, blast;
        final int cooldown, pierce, color;
        final double range;

        BeamGun(Properties p, float damage, int cooldown, int pierce, double range, int color, float blast) {
            super(p);
            this.damage = damage;
            this.cooldown = cooldown;
            this.pierce = pierce;
            this.range = range;
            this.color = color;
            this.blast = blast;
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!(level instanceof ServerLevel world)) return InteractionResultHolder.success(stack);
            Vec3 eye = player.getEyePosition(), dir = player.getLookAngle();
            Vec3 end = eye.add(dir.scale(range));
            HitResult block = world.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
            if (block.getType() != HitResult.Type.MISS) end = block.getLocation();
            List<Entity> hit = new ArrayList<>();
            for (int i = 0; i < pierce; i++) {      // 맞은 것을 빼고 다시 찾아 여러 마리를 꿰뚫는다
                Vec3 e0 = end;
                EntityHitResult e = ProjectileUtil.getEntityHitResult(player, eye, e0, new AABB(eye, e0).inflate(1.0),
                    t -> t.isPickable() && !t.isSpectator() && t != player && !hit.contains(t) && !t.isPassengerOfSameVehicle(player), eye.distanceToSqr(e0));
                if (e == null) break;
                hit.add(e.getEntity());
                if (pierce == 1) end = e.getLocation();
            }
            for (Entity e : hit) {
                e.hurt(world.damageSources().playerAttack(player), damage);
                e.igniteForSeconds(1.5F);
            }
            DustParticleOptions dust = new DustParticleOptions(new Vector3f((color >> 16 & 255) / 255F, (color >> 8 & 255) / 255F, (color & 255) / 255F), 1.1F);
            Vec3 start = eye.add(dir.scale(0.6)).add(0, -0.15, 0);
            double len = start.distanceTo(end);
            for (double d = 0; d < len; d += 0.35) {
                Vec3 q = start.add(end.subtract(start).scale(d / len));
                world.sendParticles(dust, q.x, q.y, q.z, 1, 0, 0, 0, 0);
            }
            world.sendParticles(ParticleTypes.ELECTRIC_SPARK, end.x, end.y, end.z, 12, 0.15, 0.15, 0.15, 0.2);
            if (blast > 0) world.explode(player, end.x, end.y, end.z, blast, Level.ExplosionInteraction.NONE);
            world.playSound(null, player.getX(), player.getY(), player.getZ(), sound("beam_rifle"), SoundSource.PLAYERS, 1.0F, blast > 0 ? 0.7F : 1.2F);
            if (!hit.isEmpty()) world.playSound(null, end.x, end.y, end.z, sound("beam_hit"), SoundSource.PLAYERS, 0.8F, 1.0F);
            if (blast > 0) {
                player.push(dir.scale(-0.35));      // 반동
                player.hurtMarked = true;
            }
            player.getCooldowns().addCooldown(this, cooldown);
            stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
            return InteractionResultHolder.consume(stack);
        }
    }

    /** 바주카 탄: 엔티티 없이 서버 틱마다 날아가며 연기를 남기고, 무엇이든 닿으면 터진다 */
    private static final class Shell {
        final ServerLevel world;
        final Player owner;
        Vec3 pos, vel;
        int life = 80;

        Shell(ServerLevel world, Player owner, Vec3 pos, Vec3 vel) {
            this.world = world;
            this.owner = owner;
            this.pos = pos;
            this.vel = vel;
        }

        boolean tick() {
            Vec3 next = pos.add(vel);
            HitResult b = world.clip(new ClipContext(pos, next, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, owner));
            Vec3 stop = b.getType() == HitResult.Type.MISS ? next : b.getLocation();
            EntityHitResult e = ProjectileUtil.getEntityHitResult(world, owner, pos, stop, new AABB(pos, stop).inflate(0.6), t -> t.isPickable() && !t.isSpectator() && t != owner, 0.3F);
            for (double d = 0; d < 1; d += 0.34) {
                Vec3 q = pos.add(stop.subtract(pos).scale(d));
                world.sendParticles(ParticleTypes.SMOKE, q.x, q.y, q.z, 1, 0.03, 0.03, 0.03, 0.0);
                world.sendParticles(ParticleTypes.FLAME, q.x, q.y, q.z, 1, 0.0, 0.0, 0.0, 0.0);
            }
            if (e != null || b.getType() != HitResult.Type.MISS || --life <= 0) {
                Vec3 at = e != null ? e.getLocation() : stop;
                if (e != null) e.getEntity().hurt(world.damageSources().playerAttack(owner), 10.0F);
                world.explode(owner, at.x, at.y, at.z, 2.4F, Level.ExplosionInteraction.MOB);
                world.playSound(null, at.x, at.y, at.z, sound("explosion"), SoundSource.PLAYERS, 1.2F, 1.1F);
                return true;
            }
            pos = next;
            vel = vel.add(0, -0.012, 0);
            return false;
        }
    }

    static class Bazooka extends Item {
        Bazooka(Properties p) {
            super(p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (!(level instanceof ServerLevel world)) return InteractionResultHolder.success(stack);
            Vec3 dir = player.getLookAngle();
            SHELLS.add(new Shell(world, player, player.getEyePosition().add(dir.scale(0.8)).add(0, -0.1, 0), dir.scale(1.6)));
            world.sendParticles(ParticleTypes.LARGE_SMOKE, player.getX() - dir.x, player.getEyeY() - 0.2, player.getZ() - dir.z, 6, 0.1, 0.1, 0.1, 0.02);
            world.playSound(null, player.getX(), player.getY(), player.getZ(), sound("bazooka"), SoundSource.PLAYERS, 1.0F, 1.2F);
            player.push(dir.scale(-0.2));
            player.hurtMarked = true;
            player.getCooldowns().addCooldown(this, 30);
            stack.hurtAndBreak(1, player, LivingEntity.getSlotForHand(hand));
            return InteractionResultHolder.consume(stack);
        }
    }

    private static void burn(LivingEntity target, float fire) {
        target.igniteForSeconds(fire);
        if (target.level() instanceof ServerLevel world) {
            world.sendParticles(ParticleTypes.ELECTRIC_SPARK, target.getX(), target.getY(0.6), target.getZ(), 10, 0.25, 0.3, 0.25, 0.15);
            world.playSound(null, target.getX(), target.getY(), target.getZ(), sound("saber_hit"), SoundSource.PLAYERS, 0.8F, 1.3F);
        }
    }

    static class Saber extends SwordItem {
        Saber(Properties p) {
            super(Tiers.NETHERITE, p.attributes(SwordItem.createAttributes(Tiers.NETHERITE, 7.0F, -2.2F)));
        }

        @Override
        public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
            burn(target, 3.0F);
            return super.hurtEnemy(stack, target, attacker);
        }
    }

    static class Hawk extends AxeItem {
        Hawk(Properties p) {
            super(Tiers.NETHERITE, p.attributes(AxeItem.createAttributes(Tiers.NETHERITE, 8.0F, -2.9F)));
        }

        @Override
        public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
            burn(target, 5.0F);
            return super.hurtEnemy(stack, target, attacker);
        }
    }

    /** 두 손으로 겨누는 무장 (3인칭 자세: NuClient 의 팔 자세) */
    public static boolean twoHanded(ItemStack s) {
        return s.getItem() instanceof BeamGun || s.getItem() instanceof Bazooka;
    }

    public static boolean wearsJetpack(Player p) {
        return JETPACK != null && p.getItemBySlot(EquipmentSlot.CHEST).is(JETPACK.get());
    }

    private static java.lang.reflect.Field floatTicks;

    /** 제트팩: 움직임은 클라이언트(NuClient)가, 불꽃·소리·낙하 피해 없애기·비행 경고 막기는 서버가 */
    private static void serverTick(MinecraftServer server) {
        for (Iterator<Shell> it = SHELLS.iterator(); it.hasNext();) if (it.next().tick()) it.remove();
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (!wearsJetpack(p) || p.getAbilities().flying || p.isPassenger()) continue;
            p.resetFallDistance();
            int in = NuKeys.held(p);
            boolean air = !p.onGround();
            if (air && floatTicks != null) try {
                floatTicks.setInt(p.connection, 0);
            } catch (IllegalAccessException ignored) {
            }
            if (!((in & NuKeys.JUMP) != 0 || (air && (in & NuKeys.SPRINT) != 0 && (in & NuKeys.FORWARD) != 0))) continue;
            ServerLevel world = p.serverLevel();
            Vec3 back = Vec3.directionFromRotation(0, p.getYRot()).scale(-0.35);
            for (int s = -1; s <= 1; s += 2) {
                Vec3 side = Vec3.directionFromRotation(0, p.getYRot() + 90).scale(0.18 * s);
                double x = p.getX() + back.x + side.x, y = p.getY() + 0.75, z = p.getZ() + back.z + side.z;
                world.sendParticles(ParticleTypes.FLAME, x, y, z, 1, 0.02, 0.0, 0.02, 0.01);
                world.sendParticles(ParticleTypes.SMOKE, x, y - 0.2, z, 1, 0.03, 0.0, 0.03, 0.01);
            }
            if (server.getTickCount() % 8 == 0) world.playSound(null, p.getX(), p.getY(), p.getZ(), sound("jet_loop"), SoundSource.PLAYERS, 0.35F, 1.4F);
        }
    }

    static void register(DeferredRegister.Items items, IEventBus bus) {
        try {
            floatTicks = net.minecraft.server.network.ServerGamePacketListenerImpl.class.getDeclaredField("aboveGroundTickCount");
            floatTicks.setAccessible(true);
        } catch (ReflectiveOperationException | RuntimeException e) {
            floatTicks = null;
        }
        ITEMS.add(items.registerItem("gear_beam_rifle", p -> new BeamGun(base("gear_beam_rifle", Rarity.UNCOMMON, lore("우클릭: 빔 (9 피해, 64칸)", "0.6초마다")).durability(600), 9.0F, 12, 1, 64, 0xFF6FA8, 0)));
        ITEMS.add(items.registerItem("gear_beam_magnum", p -> new BeamGun(base("gear_beam_magnum", Rarity.RARE,
            lore("우클릭: 강한 빔 (24 피해, 4마리까지 꿰뚫음, 96칸)", "맞은 곳에서 작게 터짐 (블록은 안 부서짐)", "2초마다, 반동")).durability(300), 24.0F, 40, 4, 96, 0xFF4FD8, 1.6F)));
        ITEMS.add(items.registerItem("gear_bazooka", p -> new Bazooka(base("gear_bazooka", Rarity.UNCOMMON, lore("우클릭: 로켓탄 (닿으면 폭발)", "1.5초마다, 반동", "블록 파괴는 mobGriefing 규칙을 따름")).durability(200))));
        ITEMS.add(items.registerItem("gear_beam_saber", p -> new Saber(base("gear_beam_saber", Rarity.UNCOMMON, lore("빔 칼날 (맞은 상대에 불)")).fireResistant())));
        ITEMS.add(items.registerItem("gear_heat_hawk", p -> new Hawk(base("gear_heat_hawk", Rarity.UNCOMMON, lore("달궈진 도끼날 (맞은 상대에 불)", "나무도 벤다")).fireResistant())));
        ITEMS.add(items.registerItem("gear_shield", p -> new ShieldItem(base("gear_shield", Rarity.UNCOMMON, lore("우클릭 유지: 막기 (앞쪽 공격)")).durability(900))));
        JETPACK = items.registerItem("gear_jetpack", p -> new ArmorItem(JET, ArmorItem.Type.CHESTPLATE, base("gear_jetpack", Rarity.RARE,
            lore("가슴에 입기", "점프 누르고 있기: 날아오르기", "달리기 + 앞으로: 보는 쪽으로 빠르게 날기", "입고 있으면 낙하 피해 없음")).stacksTo(1)));
        ITEMS.add(JETPACK);
        MATERIALS.register(bus);
        NeoForge.EVENT_BUS.addListener((ServerTickEvent.Post ev) -> serverTick(ev.getServer()));
    }
}
