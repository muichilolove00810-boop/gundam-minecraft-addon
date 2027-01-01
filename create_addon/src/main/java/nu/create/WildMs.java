package nu.create;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/**
 * 야생 무인 MS: 기체 모델(부품 모델 + 서 있는 자세, source/create_addon.py 가 소환 함수에서 뽑은 nu_blocks.wildms.json)을 그대로 쓰는 적 몹.
 * 땅 위를 떠서 미끄러지듯 다니고, 플레이어를 찾으면 거리를 두고 돌면서 빔을 쏜다. 쓰러뜨리면 건다리움 재료를 떨어뜨린다.
 * 벽을 뚫고 다니지 않도록 높이는 늘 지면(나뭇잎 포함) 바로 위로 맞춘다 (몸이 커서 길찾기 대신 직접 움직임).
 */
public class WildMs extends Monster {
    /** 기체 한 종류: 이름, 나오는 비율, 조종석 높이(부품 기준점), 기체 체력(데이터팩 값), 부품 [모델, 이동 xyz, 회전 xyzw, 크기] */
    public record Unit(String id, int weight, float seat, int hp, List<Part> parts) {}
    public record Part(ResourceLocation model, float[] t, float[] q, float s) {}
    private static List<Unit> units;
    private static Map<String, Unit> byId;
    private static final EntityDataAccessor<String> UNIT = SynchedEntityData.defineId(WildMs.class, EntityDataSerializers.STRING);
    private static final SoundEvent BEAM = SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath("nu", "beam_rifle"));
    private static final SoundEvent HIT = SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath("nu", "beam_hit"));
    private static final SoundEvent STEP = SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath("nu", "step"));
    private int cooldown = 60, wanderTime;
    private double orbit;
    private Vec3 wander;

    public WildMs(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        setNoGravity(true);
        noPhysics = true;
        xpReward = 60;
        orbit = random.nextDouble() * Math.PI * 2;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 160).add(Attributes.ARMOR, 12).add(Attributes.ARMOR_TOUGHNESS, 4)
            .add(Attributes.FOLLOW_RANGE, 72).add(Attributes.KNOCKBACK_RESISTANCE, 1).add(Attributes.MOVEMENT_SPEED, 0.3).add(Attributes.ATTACK_DAMAGE, 6);
    }

    // ---------- 기체 목록 ----------
    public static List<Unit> units() {
        if (units == null) {
            List<Unit> l = new ArrayList<>();
            Map<String, Unit> m = new HashMap<>();
            for (JsonElement e : GundamCreate.read("/nu_blocks.wildms.json").getAsJsonArray("units")) {
                JsonObject o = e.getAsJsonObject();
                List<Part> parts = new ArrayList<>();
                for (JsonElement pe : o.getAsJsonArray("parts")) {
                    JsonArray a = pe.getAsJsonArray();
                    parts.add(new Part(ResourceLocation.parse(a.get(0).getAsString()), new float[] {a.get(1).getAsFloat(), a.get(2).getAsFloat(), a.get(3).getAsFloat()},
                        new float[] {a.get(4).getAsFloat(), a.get(5).getAsFloat(), a.get(6).getAsFloat(), a.get(7).getAsFloat()}, a.get(8).getAsFloat()));
                }
                Unit u = new Unit(o.get("id").getAsString(), o.get("w").getAsInt(), o.get("seat").getAsFloat(), o.get("hp").getAsInt(), List.copyOf(parts));
                l.add(u);
                m.put(u.id, u);
            }
            units = List.copyOf(l);
            byId = m;
        }
        return units;
    }

    public static Unit unit(String id) {
        units();
        return byId.get(id);
    }

    static Unit pick(RandomSource r) {
        int sum = 0;
        for (Unit u : units()) sum += u.weight;
        int k = r.nextInt(Math.max(sum, 1));
        for (Unit u : units()) if ((k -= u.weight) < 0) return u;
        return units().get(0);
    }

    public String unitId() {
        return entityData.get(UNIT);
    }

    public Unit unit() {
        Unit u = unit(unitId());
        return u != null ? u : units().get(0);
    }

    public void setUnit(Unit u) {
        entityData.set(UNIT, u.id);
        float hp = Mth.clamp(u.hp / 5F, 120F, 400F);      // 자쿠 II 830 -> 166
        getAttribute(Attributes.MAX_HEALTH).setBaseValue(hp);
        setHealth(hp);
        getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(4 + u.hp / 300.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder b) {
        super.defineSynchedData(b);
        b.define(UNIT, "zaku2");
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance diff, MobSpawnType reason, SpawnGroupData data) {
        setUnit(pick(random));
        return super.finalizeSpawn(level, diff, reason, data);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putString("Unit", unitId());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Unit") && unit(tag.getString("Unit")) != null) entityData.set(UNIT, tag.getString("Unit"));
    }

    @Override
    protected void registerGoals() {
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, 10, true, false, p -> !p.isSpectator()));
    }

    // ---------- 움직임 ----------
    /** (x, z) 의 지면 높이 (나뭇잎 위) */
    private double ground(double x, double z) {
        return level().getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        LivingEntity t = getTarget();
        if (t != null && (!t.isAlive() || t.distanceToSqr(this) > 96 * 96)) {
            setTarget(null);
            t = null;
        }
        Vec3 goal;
        double speed;
        if (t != null) {      // 목표 둘레를 반지름 26 칸으로 천천히 돈다
            orbit += 0.012;
            goal = t.position().add(Math.cos(orbit) * 26, 0, Math.sin(orbit) * 26);
            speed = 0.42;
            Vec3 away = new Vec3(getX() - t.getX(), 0, getZ() - t.getZ());
            if (away.lengthSqr() < 16 * 16) {      // 너무 가까우면 먼저 물러난다 (밟고 지나가지 않게)
                if (away.lengthSqr() < 1e-3) away = new Vec3(1, 0, 0);
                goal = position().add(away.normalize().scale(12));
                orbit = Math.atan2(away.z, away.x);
            }
        } else {
            if (wander == null || --wanderTime <= 0 || wander.distanceToSqr(position()) < 4) {
                wander = position().add(random.nextGaussian() * 20, 0, random.nextGaussian() * 20);
                wanderTime = 160 + random.nextInt(200);
            }
            goal = wander;
            speed = 0.18;
        }
        Vec3 d = new Vec3(goal.x - getX(), 0, goal.z - getZ());
        double len = d.length();
        Vec3 h = len > 0.5 ? d.scale(Math.min(speed, len) / len) : Vec3.ZERO;
        double gy = Math.max(ground(getX() + h.x * 4, getZ() + h.z * 4), ground(getX(), getZ())) + 0.6;      // 조금 앞의 땅까지 보고 떠오른다
        double vy = Mth.clamp((gy - getY()) * 0.25, -0.35, 0.6);
        setDeltaMovement(h.x, vy, h.z);
        // 방향: 싸울 때는 목표를, 아니면 가는 쪽을
        double fx = t != null ? t.getX() - getX() : h.x, fz = t != null ? t.getZ() - getZ() : h.z;
        if (fx * fx + fz * fz > 1e-4) {
            float want = (float) (Mth.atan2(fz, fx) * Mth.RAD_TO_DEG) - 90F;
            float yaw = Mth.approachDegrees(getYRot(), want, 6F);
            setYRot(yaw);
            yBodyRot = yaw;
            yHeadRot = yaw;
        }
        if (h.lengthSqr() > 0.01 && tickCount % 16 == 0) level().playSound(null, getX(), getY(), getZ(), STEP, SoundSource.HOSTILE, 1.6F, 0.8F);
        if (t != null && --cooldown <= 0) {
            fire(t);
            cooldown = 45 + random.nextInt(40);
        }
    }

    @Override
    public void travel(Vec3 in) {      // 중력·마찰 없이 정한 속도 그대로
        move(net.minecraft.world.entity.MoverType.SELF, getDeltaMovement());
    }

    /** 빔 한 발: 총구(가슴 앞)에서 목표 눈높이로 곧게, 블록에 막히면 거기까지 */
    private void fire(LivingEntity t) {
        if (!(level() instanceof ServerLevel sl)) return;
        Unit u = unit();
        float yaw = getYRot() * Mth.DEG_TO_RAD;
        Vec3 fwd = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        Vec3 from = position().add(0, u.seat * 0.82, 0).add(fwd.scale(3.0)).add(fwd.yRot((float) Math.PI / 2).scale(-2.4));      // 오른손 쯤
        Vec3 to = t.getEyePosition().add(random.nextGaussian() * 0.6, random.nextGaussian() * 0.4, random.nextGaussian() * 0.6);      // 조금씩 빗나감
        BlockHitResult bh = level().clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        Vec3 end = bh.getType() == HitResult.Type.MISS ? to : bh.getLocation();
        level().playSound(null, from.x, from.y, from.z, BEAM, SoundSource.HOSTILE, 4F, 0.9F + random.nextFloat() * 0.2F);
        DustParticleOptions beam = new DustParticleOptions(new Vector3f(1F, 0.35F, 0.55F), 2.2F);
        Vec3 dir = end.subtract(from);
        int n = (int) Math.min(dir.length() * 2, 240);
        for (int i = 0; i <= n; i++) {
            Vec3 p = from.add(dir.scale(i / (double) Math.max(n, 1)));
            sl.sendParticles(beam, p.x, p.y, p.z, 1, 0, 0, 0, 0);
        }
        sl.sendParticles(ParticleTypes.FLASH, from.x, from.y, from.z, 1, 0, 0, 0, 0);
        sl.sendParticles(ParticleTypes.EXPLOSION, end.x, end.y, end.z, 2, 0.3, 0.3, 0.3, 0);
        level().playSound(null, end.x, end.y, end.z, HIT, SoundSource.HOSTILE, 2F, 1F);
        if (bh.getType() == HitResult.Type.MISS || t.getEyePosition().distanceToSqr(end) < 2.5) {
            t.hurt(damageSources().mobAttack(this), (float) getAttributeValue(Attributes.ATTACK_DAMAGE));
            if (t.getVehicle() != null && t.getVehicle() != this) t.getVehicle().hurt(damageSources().mobAttack(this), (float) getAttributeValue(Attributes.ATTACK_DAMAGE));
        }
    }

    // ---------- 기타 ----------
    @Override
    public boolean removeWhenFarAway(double d) {
        return true;
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    protected void doPush(net.minecraft.world.entity.Entity e) {}

    @Override
    public boolean causeFallDamage(float d, float m, DamageSource s) {
        return false;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource s) {
        return SoundEvents.IRON_GOLEM_HURT;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return SoundEvents.GENERIC_EXPLODE.value();
    }

    @Override
    protected float getSoundVolume() {
        return 3F;
    }

    @Override
    public void die(DamageSource s) {
        super.die(s);
        if (level() instanceof ServerLevel sl) {
            Unit u = unit();
            for (int i = 0; i < 6; i++)
                sl.sendParticles(ParticleTypes.EXPLOSION_EMITTER, getX() + random.nextGaussian() * 2, getY() + random.nextFloat() * u.seat, getZ() + random.nextGaussian() * 2, 1, 0, 0, 0, 0);
            level().playSound(null, getX(), getY() + 6, getZ(), SoundEvent.createVariableRangeEvent(ResourceLocation.fromNamespaceAndPath("nu", "explosion")), SoundSource.HOSTILE, 5F, 0.8F);
        }
    }
}
