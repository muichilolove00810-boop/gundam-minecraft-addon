package nu.create;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * 야생 무인 MS 등록과 출현.
 * 출현: 1분마다 오버월드 지상에 있는 플레이어마다 1/6 확률로 64~96 칸 떨어진 곳에 하나 (가까이에 이미 있으면 안 나옴, 평화로움이면 안 나옴).
 * 끄기: /gamerule nuWildMs false
 */
public final class NuWild {
    private NuWild() {}

    private static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, GundamCreate.ID);
    public static final DeferredHolder<EntityType<?>, EntityType<WildMs>> TYPE = TYPES.register("wild_ms",
        () -> EntityType.Builder.<WildMs>of(WildMs::new, MobCategory.MONSTER).sized(5.0F, 19.0F).eyeHeight(16.0F)
            .clientTrackingRange(16).updateInterval(2).fireImmune().build("wild_ms"));
    public static DeferredItem<Item> EGG;
    public static final GameRules.Key<GameRules.BooleanValue> RULE = GameRules.register("nuWildMs", GameRules.Category.SPAWNING, GameRules.BooleanValue.create(true));
    private static final int PERIOD = 1200, CHANCE = 6;

    static void register(DeferredRegister.Items items, IEventBus bus) {
        EGG = items.register("wild_ms_spawn_egg", () -> new DeferredSpawnEggItem(TYPE, 0x5B6B4A, 0xE0405A, new Item.Properties()));
        TYPES.register(bus);
        bus.addListener((EntityAttributeCreationEvent ev) -> ev.put(TYPE.get(), WildMs.attributes().build()));
        NeoForge.EVENT_BUS.addListener((ServerTickEvent.Post ev) -> {
            if (ev.getServer().getTickCount() % PERIOD != 0) return;
            ServerLevel level = ev.getServer().overworld();
            if (level.getDifficulty() == Difficulty.PEACEFUL || !level.getGameRules().getBoolean(RULE)) return;
            for (ServerPlayer p : level.players()) {
                if (p.isSpectator() || p.isCreative() || p.getRandom().nextInt(CHANCE) != 0) continue;
                trySpawn(level, p);
            }
        });
    }

    /** 플레이어 둘레 64~96 칸의 지상 (물 위·가까이에 이미 있으면 안 됨) */
    public static boolean trySpawn(ServerLevel level, ServerPlayer p) {
        if (p.getY() < level.getSeaLevel() - 12) return false;      // 동굴 안에서는 안 나온다
        if (!level.getEntitiesOfClass(WildMs.class, new AABB(p.blockPosition()).inflate(160)).isEmpty()) return false;
        for (int k = 0; k < 8; k++) {
            double a = p.getRandom().nextDouble() * Math.PI * 2, r = 64 + p.getRandom().nextDouble() * 32;
            int x = Mth.floor(p.getX() + Math.cos(a) * r), z = Mth.floor(p.getZ() + Math.sin(a) * r);
            if (!level.hasChunkAt(new BlockPos(x, 0, z))) continue;
            int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
            BlockPos pos = new BlockPos(x, y, z);
            if (!level.getFluidState(pos.below()).isEmpty() || !level.canSeeSky(pos)) continue;
            WildMs ms = TYPE.get().create(level);
            if (ms == null) return false;
            ms.moveTo(x + 0.5, y + 0.6, z + 0.5, p.getRandom().nextFloat() * 360F, 0);
            ms.finalizeSpawn(level, level.getCurrentDifficultyAt(pos), MobSpawnType.EVENT, null);
            level.addFreshEntity(ms);
            Component name = Component.translatable("item.nu_blocks.unit_" + ms.unitId());
            p.displayClientMessage(Component.translatable("message.nu_blocks.wild_ms", name).withStyle(ChatFormatting.RED), true);
            level.playSound(null, p.getX(), p.getY(), p.getZ(), SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.HOSTILE, 1F, 0.6F);
            return true;
        }
        return false;
    }
}
