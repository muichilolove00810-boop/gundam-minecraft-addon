package nu.blocks;

import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.phys.Vec3;

/** 제트팩 비행 (플레이어 움직임은 클라이언트가 정한다): 점프 유지 = 상승, 공중에서 달리기 + 앞 = 보는 쪽으로 빠르게 */
final class GearClient {
    private static final double LIFT = 0.16, CLIMB = 0.55, PUSH = 0.14, DASH = 1.15;

    static void tick(Minecraft mc) {
        LocalPlayer p = mc.player;
        if (p == null || mc.isPaused() || !Gear.wearsJetpack(p) || p.getAbilities().flying || p.isPassenger() || p.isFallFlying()) return;
        var in = p.input.keyPresses;
        Vec3 v = p.getDeltaMovement();
        boolean air = !p.onGround();
        if (in.jump()) v = new Vec3(v.x, Math.min(CLIMB, Math.max(v.y, -0.2) + LIFT), v.z);
        if (air && in.forward() && (in.sprint() || p.isSprinting())) {
            Vec3 look = p.getLookAngle();
            v = v.add(look.scale(PUSH));
            double h = Math.hypot(v.x, v.z);
            if (h > DASH) v = new Vec3(v.x / h * DASH, v.y, v.z / h * DASH);
            if (!in.jump()) v = new Vec3(v.x, Math.max(v.y, look.y * DASH * 0.8 - 0.02), v.z);      // 보는 높이로 날고, 떨어지지 않는다
        } else if (air && in.shift()) v = new Vec3(v.x, Math.max(v.y, -0.35), v.z);      // 웅크리기: 천천히 내려온다
        p.setDeltaMovement(v);
        if (in.jump() || (air && in.forward() && p.isSprinting())) p.resetFallDistance();
    }

    private GearClient() {}
}
