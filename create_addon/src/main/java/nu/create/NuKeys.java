package nu.create;

import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.minecraft.world.level.storage.loot.predicates.LootItemConditionType;
import net.minecraft.world.scores.Objective;
import net.minecraft.world.scores.Scoreboard;
import net.neoforged.neoforge.network.handling.IPayloadContext;

/**
 * 조종 키. 클라이언트가 눌린 키를 비트로 보낸다.
 * 아래 7 비트(1 앞 2 뒤 4 왼쪽 8 오른쪽 16 위 32 아래 64 발사, 분리 유닛 키)는 점수 ms_key 로,
 * 나머지(이동 키)는 26.3 의 플레이어 입력 조건을 대신하는 nu_blocks:input 조건이 읽는다.
 */
public final class NuKeys {
    private NuKeys() {}

    public static final int FORWARD = 1 << 7, BACKWARD = 1 << 8, LEFT = 1 << 9, RIGHT = 1 << 10, JUMP = 1 << 11, SNEAK = 1 << 12, SPRINT = 1 << 13;
    private static final Map<UUID, Integer> HELD = new ConcurrentHashMap<>();

    public record Keys(int bits) implements CustomPacketPayload {
        public static final Type<Keys> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(GundamCreate.ID, "keys"));
        public static final StreamCodec<RegistryFriendlyByteBuf, Keys> CODEC = StreamCodec.composite(ByteBufCodecs.VAR_INT, Keys::bits, Keys::new);

        @Override
        public Type<Keys> type() {
            return TYPE;
        }
    }

    static void receive(Keys keys, IPayloadContext context) {
        context.enqueueWork(() -> {
            if (!(context.player() instanceof ServerPlayer player)) return;
            HELD.put(player.getUUID(), keys.bits());
            Scoreboard board = player.getServer().getScoreboard();
            Objective key = board.getObjective("ms_key");
            if (key != null) board.getOrCreatePlayerScore(player, key).set(keys.bits() & 127);
        });
    }

    static void forget(UUID id) {
        HELD.remove(id);
    }

    public static int held(Entity e) {
        return e instanceof ServerPlayer p ? HELD.getOrDefault(p.getUUID(), 0) : 0;
    }

    /** 26.3 {"condition":"entity_properties","predicate":{"type_specific":{"type":"player","input":{...}}}} 대신 */
    public record Input(Optional<Boolean> forward, Optional<Boolean> backward, Optional<Boolean> left, Optional<Boolean> right,
                        Optional<Boolean> jump, Optional<Boolean> sneak, Optional<Boolean> sprint) implements LootItemCondition {
        public static final MapCodec<Input> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("forward").forGetter(Input::forward),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("backward").forGetter(Input::backward),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("left").forGetter(Input::left),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("right").forGetter(Input::right),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("jump").forGetter(Input::jump),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("sneak").forGetter(Input::sneak),
            com.mojang.serialization.Codec.BOOL.optionalFieldOf("sprint").forGetter(Input::sprint)).apply(i, Input::new));

        @Override
        public LootItemConditionType getType() {
            return GundamCreate.INPUT.get();
        }

        @Override
        public boolean test(LootContext context) {
            Entity e = context.getParamOrNull(LootContextParams.THIS_ENTITY);
            if (!(e instanceof ServerPlayer)) return false;
            int b = held(e);
            return is(forward, b, FORWARD) && is(backward, b, BACKWARD) && is(left, b, LEFT) && is(right, b, RIGHT)
                && is(jump, b, JUMP) && is(sneak, b, SNEAK) && is(sprint, b, SPRINT);
        }

        private static boolean is(Optional<Boolean> want, int bits, int bit) {
            return want.isEmpty() || want.get() == ((bits & bit) != 0);
        }
    }
}
