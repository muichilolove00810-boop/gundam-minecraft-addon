package nu.blocks;

import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.scores.Objective;
import net.minecraft.world.scores.Scoreboard;

/** 분리 유닛 조종 키. 클라이언트가 눌린 키를 비트로 보내면 점수 ms_key 에 넣고, 움직임은 데이터팩이 처리한다 */
public final class UnitKeys {
    /** 1 앞 2 뒤 4 왼쪽 8 오른쪽 16 위 32 아래 64 발사 */
    public record Keys(int bits) implements CustomPacketPayload {
        public static final Type<Keys> TYPE = new Type<>(Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "keys"));
        public static final StreamCodec<RegistryFriendlyByteBuf, Keys> CODEC = StreamCodec.composite(ByteBufCodecs.VAR_INT, Keys::bits, Keys::new);

        @Override
        public Type<Keys> type() {
            return TYPE;
        }
    }

    static void register() {
        PayloadTypeRegistry.serverboundPlay().register(Keys.TYPE, Keys.CODEC);
        ServerPlayNetworking.registerGlobalReceiver(Keys.TYPE, (keys, context) -> {
            ServerPlayer player = context.player();
            Scoreboard board = player.level().getServer().getScoreboard();
            Objective key = board.getObjective("ms_key");
            if (key != null) board.getOrCreatePlayerScore(player, key).set(keys.bits() & 127);
        });
    }

    private UnitKeys() {}
}
