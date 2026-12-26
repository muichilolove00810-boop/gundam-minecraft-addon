package nu.create;

import java.util.Collection;
import java.util.EnumSet;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.coordinates.Coordinates;
import net.minecraft.commands.arguments.coordinates.RotationArgument;
import net.minecraft.commands.arguments.coordinates.Vec3Argument;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.RelativeMovement;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;

/**
 * 26.3 의 rotate 명령 (1.21.2 에 생김): 위치는 그대로 두고 방향만 바꾼다 (탄 것에서 내리지 않음).
 * rotate &lt;대상&gt; &lt;방향&gt; | rotate &lt;대상&gt; facing &lt;위치&gt; | rotate &lt;대상&gt; facing entity &lt;대상&gt; [eyes|feet]
 */
final class RotateCommand {
    private RotateCommand() {}

    static void register(CommandDispatcher<CommandSourceStack> d) {
        d.register(Commands.literal("rotate").requires(s -> s.hasPermission(2))
            .then(Commands.argument("targets", EntityArgument.entities())
                .then(Commands.argument("rotation", RotationArgument.rotation()).executes(c -> {
                    Vec2 r = RotationArgument.getRotation(c, "rotation").getRotation(c.getSource());
                    return each(c, e -> set(e, r.y, r.x));
                }))
                .then(Commands.literal("facing")
                    .then(Commands.argument("location", Vec3Argument.vec3()).executes(c -> {
                        Vec3 at = Vec3Argument.getVec3(c, "location");
                        return each(c, e -> look(e, at));
                    }))
                    .then(Commands.literal("entity")
                        .then(Commands.argument("facingEntity", EntityArgument.entity())
                            .executes(c -> facing(c, EntityAnchorArgument.Anchor.FEET))
                            .then(Commands.argument("facingAnchor", EntityAnchorArgument.anchor())
                                .executes(c -> facing(c, EntityAnchorArgument.getAnchor(c, "facingAnchor")))))))));
    }

    private static int facing(CommandContext<CommandSourceStack> c, EntityAnchorArgument.Anchor anchor) throws CommandSyntaxException {
        Entity target = EntityArgument.getEntity(c, "facingEntity");
        Vec3 at = anchor.apply(target);
        return each(c, e -> look(e, at));
    }

    private interface Op {
        void run(Entity e);
    }

    private static int each(CommandContext<CommandSourceStack> c, Op op) throws CommandSyntaxException {
        Collection<? extends Entity> list = EntityArgument.getEntities(c, "targets");
        for (Entity e : list) op.run(e);
        return list.size();
    }

    private static void look(Entity e, Vec3 at) {
        Vec3 from = EntityAnchorArgument.Anchor.FEET.apply(e);
        double dx = at.x - from.x, dy = at.y - from.y, dz = at.z - from.z, h = Math.sqrt(dx * dx + dz * dz);
        set(e, Mth.wrapDegrees((float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F), Mth.wrapDegrees((float) (-(Mth.atan2(dy, h) * Mth.RAD_TO_DEG))));
    }

    static void set(Entity e, float yaw, float pitch) {
        pitch = Mth.clamp(Mth.wrapDegrees(pitch), -90F, 90F);
        yaw = Mth.wrapDegrees(yaw);
        if (e instanceof ServerPlayer p) {      // 플레이어는 위치 0 만큼 상대 이동 + 방향 (클라이언트에 방향을 알린다)
            p.connection.teleport(0, 0, 0, yaw, pitch, EnumSet.of(RelativeMovement.X, RelativeMovement.Y, RelativeMovement.Z));
        }
        e.setYRot(yaw);
        e.setXRot(pitch);
        e.setYHeadRot(yaw);
        e.setYBodyRot(yaw);
        e.yRotO = yaw;
        e.xRotO = pitch;
    }
}
