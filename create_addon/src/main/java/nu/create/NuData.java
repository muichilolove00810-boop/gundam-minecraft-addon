package nu.create;

import java.util.List;
import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;

/**
 * 26.3 아이템 컴포넌트를 1.21.1 에서 대신하는 것 (source/neo_port.py 가 데이터팩을 이 이름으로 바꾼다).
 * nu_blocks:model = 26.3 item_model (assets/&lt;ns&gt;/nu26/items/&lt;path&gt;.json 을 모드가 그린다),
 * nu_blocks:cmd = 26.3 custom_model_data, nu_blocks:overlay = 26.3 equippable 의 camera_overlay.
 */
public final class NuData {
    private NuData() {}

    /** 26.3 custom_model_data: 색은 정수 RGB 또는 [r,g,b] (0~1) */
    public record Cmd(List<Float> floats, List<Boolean> flags, List<String> strings, List<Integer> colors) {
        private static final Codec<Integer> COLOR = Codec.either(Codec.INT, Codec.FLOAT.listOf()).xmap(e -> e.map(i -> i, Cmd::rgb), Either::left);
        public static final Codec<Cmd> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.FLOAT.listOf().optionalFieldOf("floats", List.of()).forGetter(Cmd::floats),
            Codec.BOOL.listOf().optionalFieldOf("flags", List.of()).forGetter(Cmd::flags),
            Codec.STRING.listOf().optionalFieldOf("strings", List.of()).forGetter(Cmd::strings),
            COLOR.listOf().optionalFieldOf("colors", List.of()).forGetter(Cmd::colors)).apply(i, Cmd::new));
        public static final StreamCodec<ByteBuf, Cmd> STREAM = StreamCodec.composite(
            ByteBufCodecs.FLOAT.apply(ByteBufCodecs.list()), Cmd::floats,
            ByteBufCodecs.BOOL.apply(ByteBufCodecs.list()), Cmd::flags,
            ByteBufCodecs.STRING_UTF8.apply(ByteBufCodecs.list()), Cmd::strings,
            ByteBufCodecs.INT.apply(ByteBufCodecs.list()), Cmd::colors, Cmd::new);

        private static int rgb(List<Float> l) {
            int c = 0;
            for (int k = 0; k < 3; k++) c = c << 8 | Math.round(Math.clamp(k < l.size() ? l.get(k) : 0F, 0F, 1F) * 255F);
            return c;
        }
    }

    public static final StreamCodec<ByteBuf, ResourceLocation> ID = ResourceLocation.STREAM_CODEC;
}
