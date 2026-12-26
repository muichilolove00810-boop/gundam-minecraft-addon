package nu.create;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.util.KeyDispatchDataCodec;
import net.minecraft.util.Mth;
import net.minecraft.world.level.levelgen.DensityFunction;

/**
 * 26.3 에 생긴 밀도 함수 (우주 차원의 행성 모양에 쓴다). 26.3 판과 같은 계산.
 * gradient: 한 축 좌표에 따라 직선으로 (tiling repeat = 구간을 되풀이, 없으면 구간 밖은 끝 값), sqrt: 제곱근 (음수는 0)
 */
final class NuDensity {
    private NuDensity() {}

    record Gradient(String axis, int fromCoordinate, int toCoordinate, double fromValue, double toValue, String tiling) implements DensityFunction.SimpleFunction {
        static final MapCodec<Gradient> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.STRING.fieldOf("axis").forGetter(Gradient::axis),
            Codec.INT.fieldOf("from_coordinate").forGetter(Gradient::fromCoordinate),
            Codec.INT.fieldOf("to_coordinate").forGetter(Gradient::toCoordinate),
            Codec.DOUBLE.fieldOf("from_value").forGetter(Gradient::fromValue),
            Codec.DOUBLE.fieldOf("to_value").forGetter(Gradient::toValue),
            Codec.STRING.optionalFieldOf("tiling", "clamp").forGetter(Gradient::tiling)).apply(i, Gradient::new));
        static final KeyDispatchDataCodec<Gradient> KEY = KeyDispatchDataCodec.of(CODEC);

        @Override
        public double compute(FunctionContext c) {
            int p = switch (axis) {
                case "x" -> c.blockX();
                case "z" -> c.blockZ();
                default -> c.blockY();
            };
            int range = toCoordinate - fromCoordinate;
            if (range == 0) return fromValue;
            double factor = (toValue - fromValue) / range;
            if (tiling.equals("repeat")) return fromValue + Math.floorMod(p - fromCoordinate, range) * factor;
            return fromValue + (Mth.clamp(p, Math.min(fromCoordinate, toCoordinate), Math.max(fromCoordinate, toCoordinate)) - fromCoordinate) * factor;
        }

        @Override
        public double minValue() {
            return Math.min(fromValue, toValue);
        }

        @Override
        public double maxValue() {
            return Math.max(fromValue, toValue);
        }

        @Override
        public KeyDispatchDataCodec<? extends DensityFunction> codec() {
            return KEY;
        }
    }

    record Sqrt(DensityFunction argument) implements DensityFunction {
        static final MapCodec<Sqrt> CODEC = DensityFunction.HOLDER_HELPER_CODEC.fieldOf("argument").xmap(Sqrt::new, Sqrt::argument);
        static final KeyDispatchDataCodec<Sqrt> KEY = KeyDispatchDataCodec.of(CODEC);

        @Override
        public double compute(FunctionContext c) {
            return Math.sqrt(Math.max(0, argument.compute(c)));
        }

        @Override
        public void fillArray(double[] a, ContextProvider p) {
            argument.fillArray(a, p);
            for (int i = 0; i < a.length; i++) a[i] = Math.sqrt(Math.max(0, a[i]));
        }

        @Override
        public DensityFunction mapAll(Visitor v) {
            return v.apply(new Sqrt(argument.mapAll(v)));
        }

        @Override
        public double minValue() {
            return Math.sqrt(Math.max(0, argument.minValue()));
        }

        @Override
        public double maxValue() {
            return Math.sqrt(Math.max(0, argument.maxValue()));
        }

        @Override
        public KeyDispatchDataCodec<? extends DensityFunction> codec() {
            return KEY;
        }
    }
}
