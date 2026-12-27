// 탑승형 거대 기체 (베드락): 조종, 무장, 조종석/추적 카메라, HUD. bedrock_pack.py 가 MECHS 표를 채운다
import { world, system, InputButton, ButtonState, EntityDamageCause, ItemStack, EquipmentSlot, BlockVolume, MolangVariableMap, GameMode } from "@minecraft/server";
import { KEYS, BLOCKS, SITES } from "./sites.js";

/** @type {Record<string, any>} */
const MECHS = /*DATA*/ {};
const FAMILY = "gundam_mech";
const WEAPONS = ["saber", "rifle", "bazooka", "funnel", "vulcan"]; // 핫바 1~5
/** 무장 종류 -> 탄 모양, 터지는 반경, 발사 소리와 음높이. 대미지(d), 대기(cd), 총구(m)는 MECHS 표에 있다 @type {Record<string, any>} */
const KIND = {
  beam: ["shot_beam", 1.5, "beam_rifle", 1], rapid: ["shot_beam", 1, "beam_rifle", 1.25], beam2: ["shot_beam", 1.5, "beam_rifle", 0.95], beam3: ["shot_beam", 2, "beam_rifle", 0.85], mega: ["shot_beam", 4, "beam_rifle", 0.65], sat: ["shot_beam", 7, "beam_rifle", 0.5],
  bz: ["shot_rocket", 4, "bazooka", 1], grenade: ["shot_rocket", 3.5, "bazooka", 1.1], missile: ["shot_rocket", 3, "bazooka", 1.35],
  mg: ["shot_bullet", 0, "vulcan", 0.8], gat: ["shot_bullet", 0, "vulcan", 1.1], vulcan: ["shot_bullet", 0, "vulcan", 1],
};
/** 근접 무장: 닿는 거리들, 반경 (기체 배율을 곱한다) @type {Record<string, any>} */
const REACH = { melee: [[9], 9], fist: [[10], 6], whip: [[8, 15, 22], 5], flame: [[7, 13], 5] };
const SPEED = { walk: 0.42, fly: 1.15 }; // 블록/틱
const PREFIX = "gundam:w_";
const TF_TICKS = 25; // 변신에 걸리는 시간
const FX = ["gundam_shot", "gundam_lift", "gundam_fx", "gundam_deck"]; // 맞지 않는 것들: 탄, 와이어, 잔해, 방어막, 분리 유닛
const WRECK = ["torso", "waist", "head", "hoodL", "hoodR", "uarmL", "uarmR", "farmL", "farmR", "thighL", "thighR", "shinL", "shinR", "footL", "footR", "shield", "rifle", "bazooka", "wingL", "wingR"]; // gundam:part 번호
const NTD_TICKS = 6000, SPACE_UP = 300, SPACE_DOWN = 5; // 디스트로이 모드 5분, 우주로 나가는 높이, 지상으로 떨어지는 높이

/** 조종 중인 기체의 상태 (다시 불러오면 새로 만든다) @type {Map<string, any>} */
const state = new Map();
/** 날아가는 탄 @type {any[]} */
const shots = [];

const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
const len = (a) => Math.hypot(a.x, a.y, a.z);
const unit = (a) => { const l = len(a) || 1; return { x: a.x / l, y: a.y / l, z: a.z / l }; };
const rad = (d) => (d * Math.PI) / 180;
/** 기체 좌표(x 왼쪽, y 위, z 앞) -> 세계 좌표 */
const place = (loc, yaw, p) => {
  const c = Math.cos(rad(yaw)), s = Math.sin(rad(yaw));
  return { x: loc.x + p[0] * c - p[2] * s, y: loc.y + p[1], z: loc.z + p[0] * s + p[2] * c };
};
const idOf = (mech) => mech.typeId.slice("gundam:".length);
const pilotOf = (mech) => mech.getComponent("minecraft:rideable")?.getRiders().find((r) => r.typeId === "minecraft:player");
const mechOf = (player) => {
  const m = player.getComponent("minecraft:riding")?.entityRidingOn;
  return m && MECHS[idOf(m)] ? m : undefined;
};
const setProp = (mech, k, v) => { if (mech.getProperty("gundam:" + k) !== v) mech.setProperty("gundam:" + k, v); };
// 기체 방향: 엔티티는 돌리지 않고 gundam:yaw 로 모델만 돌린다 (베드락은 탄 것이 돌면 탄 사람 시선도 같이 돌려서, 기체를 시선에 맞추면 계속 빙글빙글 돈다)
const yawOf = (mech) => { const y = Number(mech.getProperty("gundam:yaw") ?? -181); return y < -180 ? mech.getRotation().y : y; };
const faceTo = (mech, y) => { y = Math.round((((y % 360) + 540) % 360 - 180) * 10) / 10; if (mech.getProperty("gundam:yaw") !== y) mech.setProperty("gundam:yaw", y); };
const tfOf = (mech) => Number(mech.getProperty("gundam:tf") ?? 0);
const newState = (player) => ({ pilot: player.id, hop: 0, body: undefined, ntdEnd: system.currentTick + NTD_TICKS, want: 0, lastY: 0, swap: false, drone: undefined, dcd: 0, psy: { ps: 600, pe: 2000, pf: 0, pt: 0, pc: 0, pr: 0, px: 0, pw: 0, r: 0, ready: false, e: undefined }, cd: {}, chase: false, funnel: 0, weapon: 0, fire: 0, tfEnd: 0, air: false, fall: 0, foot: 1 });
const sound = (dim, id, loc, volume = 4, pitch = 1) => dim.playSound("gundam." + id, loc, { volume, pitch });

// ---------- 탑승 / 하차 ----------
// 추가 장비 (equip.py 와 같은 값): 장착 1 / 분리 0. 미사일 4발씩, 다 쓰면 분리(퍼지), 30초 뒤 다시 장착. 날 때 연료를 쓰고 방패는 막을 때마다 닳는다
const EQ_F = 200, EQ_S = 10, SALVO = 4;
const eqs = new Map();
function eqOf(mech) {
  let e = eqs.get(mech.id);
  if (!e) {
    const m = MECHS[idOf(mech)], on = !!m?.eq && mech.getProperty("gundam:eq") !== false;
    e = { on, ammo: on ? m.eq.n : 0, cd: 0, fmax: on ? m.eq.f : EQ_F, smax: on ? m.eq.sq : EQ_S, broke: 0, sr: 0 };
    e.fuel = e.fmax; e.sh = e.smax; eqs.set(mech.id, e);
  }
  return e;
}
function eqSet(mech, m, e, on) {
  e.on = on; e.ammo = on ? m.eq.n : 0; e.fmax = on ? m.eq.f : EQ_F; e.smax = on ? m.eq.sq : EQ_S; e.fuel = Math.min(e.fuel, e.fmax); e.sh = Math.min(e.sh, e.smax);
  setProp(mech, "eq", on);
}
function eqUse(player, mech) {
  const m = MECHS[idOf(mech)], e = eqOf(mech), now = system.currentTick, dim = mech.dimension, t = tfOf(mech);
  if (!m.eq || e.cd > now || t === 1 || t === 3 || isDown(mech)) return;
  if (e.on && e.ammo > 0 && m.eq.w) {
    e.ammo = Math.max(0, e.ammo - SALVO); e.cd = now + m.eq.w.cd;
    const d = m.eq.w, to = aim(player, mech), from = muzzles(mech, player, d), k = KIND[d.k];
    for (const p of from) { shoot(mech, player, d.k, p, to, d.d); muzzleFx(mech, d.k, p); }
    sound(dim, k[2], from[0], 6, k[3]);
    return;
  }
  if (e.on) {
    eqSet(mech, m, e, false); e.cd = now + 600;
    sound(dim, "undock", mech.location, 6, 0.7);
    dim.spawnParticle("minecraft:huge_explosion_emitter", add(mech.location, { x: 0, y: 16 * m.K, z: 0 }));
    player.onScreenDisplay.setActionBar("§6추가 장비 분리 (퍼지): 30초 뒤 다시 장착할 수 있음");
  } else {
    eqSet(mech, m, e, true); e.cd = now + 20;
    sound(dim, "dock", mech.location, 6, 1);
    player.onScreenDisplay.setActionBar("§6추가 장비 장착: 미사일 보급, 연료·실드 증가");
  }
}
const eqText = (m, e, now) => !m.eq ? "" : e.on ? (m.eq.w && e.ammo > 0 ? `§6추가 장비 §r미사일 ${e.ammo}/${m.eq.n}` : "§6추가 장비 §r사용: 분리 (퍼지)") : e.cd > now ? `§7추가 장비 보급 중 ${Math.ceil((e.cd - now) / 20)}초` : "§6추가 장비 §r사용: 다시 장착";
function kit(player, mech) {
  const inv = player.getComponent("minecraft:inventory")?.container, box = mech.getComponent("minecraft:inventory")?.container;
  if (!inv || !box) return;
  for (let i = 0; i < 9; i++) inv.swapItems(i, i, box); // 핫바는 기체 안에 보관
  const m = MECHS[idOf(mech)];
  WEAPONS.forEach((w, i) => {
    const d = m.w[String(i + 1)];
    if (!d) return;
    const it = new ItemStack(PREFIX + w, 1);
    it.nameTag = "§r§6" + d.n;
    it.setLore([`§7대미지 ${d.d}`]);
    inv.setItem(i, it);
  });
  if (m.shield) inv.setItem(5, new ItemStack(PREFIX + "shield", 1));
  if (m.tf || m.form) { const it = new ItemStack(PREFIX + "tf", 1); it.nameTag = "§r§b변신: " + (m.tf ?? m.form).name; inv.setItem(6, it); }
  if (m.combo && m.combo.role !== "member") inv.setItem(7, new ItemStack(PREFIX + "combo", 1));
  else if (m.dr) { const it = new ItemStack(PREFIX + "unit", 1); it.nameTag = "§r§b" + m.dr.n + " 조종"; it.setLore(["§7들고 있으면 이동키로 유닛이 움직입니다", "§7사용: 사격"]); inv.setItem(7, it); }
  else if (m.ntd) { const it = new ItemStack(PREFIX + "psycho", 1); it.setLore(["§7사용: 방어막 켜기 / 끄기, 준비되면 각성"]); inv.setItem(7, it); }
  inv.setItem(8, new ItemStack(PREFIX + "view", 1));
  const free = m.eq ? [6, 7, 5].find((i) => !inv.getItem(i)) : undefined;
  if (free !== undefined) { const it = new ItemStack(PREFIX + "equip", 1); it.nameTag = "§r§6추가 장비"; it.setLore([m.eq.w ? `§7사용: 미사일 ${SALVO}발 일제 사격 (${m.eq.n}발)` : "§7사용: 장비 분리", "§7다 쓰면 사용: 분리, 30초 뒤 사용: 다시 장착", ...m.eq.names.map((n) => "§8· " + n)]); inv.setItem(free, it); }
}
const cleanHotbar = (player) => {
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId.startsWith(PREFIX)) inv.setItem(i, undefined);
};
function returnItems(player, mech) {
  const inv = player.getComponent("minecraft:inventory")?.container, box = mech.getComponent("minecraft:inventory")?.container;
  if (!inv || !box) return;
  for (let i = 0; i < 9; i++) {
    if (!box.getItem(i)) continue;
    if (!inv.getItem(i)) box.swapItems(i, i, inv);
    else { const rest = inv.addItem(/** @type {ItemStack} */ (box.getItem(i))); box.setItem(i, undefined); if (rest) player.dimension.spawnItem(rest, player.location); }
  }
}
/** 정면 카메라가 끝나는 시각 @type {Map<string, number>} */
const cine = new Map();
const inCine = (player) => (cine.get(player.id) ?? 0) > system.currentTick;
/** 변신, 분리, 합체: 기체 정면에서 본다. /scriptevent gundam:cine off 로 끈다 */
function front(player, mech, ticks) {
  if (world.getDynamicProperty("cine") === false) return;
  const m = MECHS[idOf(mech)], dim = mech.dimension, yaw = yawOf(mech), mid = place(mech.location, yaw, [0, 10.5 * m.K, 4]), dir = unit(sub(place(mid, yaw, [0, 2 * m.K, 26 * m.K]), mid));
  let d = 26 * m.K;
  try { const b = dim.getBlockFromRay(mid, dir, { maxDistance: d }); if (b) d = Math.max(6, len(sub(add(b.block.location, b.faceLocation), mid)) - 1.5); } catch { /* 불러오지 않은 구역 */ }
  player.setPropertyOverrideForEntity(mech, "gundam:cockpit", false);
  player.camera.setCamera("minecraft:free", { location: add(mid, dir, d), facingLocation: mid });
  cine.set(player.id, system.currentTick + ticks);
}
/** 시점: 조종석(모니터 화면, 조종사에게만 보임) <-> 추적 카메라 */
function view(player, mech, chase) {
  if (inCine(player)) return; // 정면 카메라가 끝나면 다시 부른다
  player.setPropertyOverrideForEntity(mech, "gundam:cockpit", !chase);
  if (chase) player.camera.setCamera("gundam:chase");
  else { player.camera.clear(); player.camera.fade({ fadeColor: { red: 0.02, green: 0.07, blue: 0.1 }, fadeTime: { fadeInTime: 0, holdTime: 0.35, fadeOutTime: 0.8 } }); }
}
function board(player, mech) {
  mech.setDynamicProperty("owner", player.id);
  player.setDynamicProperty("mech", mech.id);
  kit(player, mech);
  const st = newState(player), left = mech.getDynamicProperty("ntdLeft");
  if (typeof left === "number") { st.ntdEnd = system.currentTick + left; mech.setDynamicProperty("ntdLeft", undefined); }
  st.lastY = mech.location.y;
  state.set(mech.id, st);
  view(player, mech, false);
  const m = MECHS[idOf(mech)];
  player.onScreenDisplay.setTitle("§f" + m.en, { subtitle: "§7" + m.ko, fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 10 });
  player.sendMessage("§6[조종]§r 이동키 이동 · 점프 상승 · 아이템 사용 공격 · 1~5 무장 · 6 방패" + (m.tf || m.form ? " · 7 변신" : "") + (m.combo && m.combo.role !== "member" ? " · 8 합체/분리" : m.dr ? " · 8 분리 유닛" : m.ntd ? " · 8 사이코 필드" : "") + " · 9 시점 전환 · 웅크리기 하차");
  sound(player.dimension, "boot", player.location, 1);
}
/** 조종 상태를 지우고 물건을 돌려준다 (자리 이동은 하지 않는다) */
function release(player, mech) {
  cleanHotbar(player);
  if (!inCine(player)) player.camera.clear();
  player.setDynamicProperty("mech", undefined);
  if (!mech?.isValid) return;
  player.setPropertyOverrideForEntity(mech, "gundam:cockpit", false);
  const old = state.get(mech.id);
  if (old) { dock(mech, old, true); fieldOff(mech, old, false); }
  returnItems(player, mech);
  mech.setDynamicProperty("owner", undefined);
  for (const p of ["weapon", "hold", "move"]) setProp(mech, p, 0);
  for (const p of ["fire", "guard", "left", "orbit"]) setProp(mech, p, false);
  state.delete(mech.id);
}
function leave(player) {
  cine.delete(player.id);
  const mech = world.getEntity(String(player.getDynamicProperty("mech") ?? ""));
  release(player, mech);
  if (!mech?.isValid || mech.dimension.id !== player.dimension.id) return;
  const t = tfOf(mech);
  if (t === 1) mech.setProperty("gundam:tf", 2); // 변신 도중에 내리면 바로 끝낸다
  if (t === 3) mech.setProperty("gundam:tf", 0);
  if (tfOf(mech) === 0 && grounded(mech) && !MECHS[idOf(mech)].ship && startLift(player, mech, false)) return;
  const w = MECHS[idOf(mech)].K * 6;
  player.teleport(place(mech.location, yawOf(mech), [w, 1, 0]), { checkForBlocks: true });
  player.addEffect("slow_falling", 100, { showParticles: false });
}

// ---------- 승하차 와이어 ----------
/** @type {any[]} */
const lifts = [];
const busy = (mech) => lifts.some((l) => l.mech.id === mech.id);
/** up: 땅에서 가슴까지 올라가 탑승, 아니면 가슴에서 땅으로 내려간다 */
function startLift(player, mech, up) {
  const m = MECHS[idOf(mech)], top = m.seat - 3.6 * m.K, at = place(mech.location, yawOf(mech), [0, up ? 0.1 : top, 4.6 * m.K]);
  try {
    const e = mech.dimension.spawnEntity("gundam:lift", at);
    e.setRotation({ x: 0, y: yawOf(mech) });
    e.setProperty("gundam:len", up ? Math.min(40, top) : 0);
    if (!e.getComponent("minecraft:rideable")?.addRider(player)) { e.remove(); return false; }
    lifts.push({ e, mech, player, up, y: up ? 0.1 : top, top, wait: 10, at });
  } catch { return false; } // 불러오지 않은 구역
  setProp(mech, "move", 3); // 무릎을 굽힌다
  return true;
}
function runLifts() {
  for (let i = lifts.length - 1; i >= 0; i--) {
    const l = lifts[i], m = l.mech.isValid ? MECHS[idOf(l.mech)] : undefined;
    const riding = l.e.isValid && l.player.isValid && l.e.getComponent("minecraft:rideable")?.getRiders().some((r) => r.id === l.player.id);
    const end = () => { lifts.splice(i, 1); if (l.mech.isValid) setProp(l.mech, "move", 0); if (l.e.isValid) l.e.remove(); };
    if (!m || (!riding && l.wait <= 5)) { if (l.player.isValid) l.player.addEffect("slow_falling", 100, { showParticles: false }); end(); continue; }
    if (l.wait-- > 0) continue;
    l.y += l.up ? 0.6 : -0.6;
    l.e.setProperty("gundam:len", Math.max(0, Math.min(40, l.top - l.y)));
    const at = { x: l.at.x, y: l.mech.location.y + Math.max(0.1, l.y), z: l.at.z };
    if (l.up && l.y >= l.top) {
      const { mech, player } = l;
      end();
      system.run(() => { if (mech.isValid && player.isValid) mech.getComponent("minecraft:rideable")?.addRider(player); });
    } else if (!l.up && l.y <= 0.1) {
      const p = l.player;
      end();
      system.run(() => { if (p.isValid) { p.teleport(at, { checkForBlocks: true }); p.addEffect("slow_falling", 40, { showParticles: false }); } });
    } else l.e.teleport(at);
  }
}
// ---------- 도색: 기체는 회색으로 태어난다. 염료로 우클릭하면 그 색, 반딧불 먹물 주머니는 원작 색, 점토 덩이는 다시 회색 ----------
const DYES = ["white", "light_gray", "gray", "black", "brown", "red", "orange", "yellow", "lime", "green", "cyan", "light_blue", "blue", "purple", "magenta", "pink"];
const DYE_KO = ["하얀색", "회백색", "회색", "검은색", "갈색", "빨간색", "주황색", "노란색", "연두색", "초록색", "청록색", "하늘색", "파란색", "보라색", "자홍색", "분홍색"];
/** gundam:paint 값 (0 회색, 1 원작, 2~17 염료) */
function paintOf(typeId) {
  if (typeId === "minecraft:clay_ball") return 0;
  if (typeId === "minecraft:glow_ink_sac") return 1;
  const i = DYES.findIndex((d) => typeId === `minecraft:${d}_dye`);
  return i < 0 ? undefined : i + 2;
}
function paint(player, mech, v) {
  if (!mech.isValid || !player.isValid) return;
  mech.setProperty("gundam:paint", v);
  if (player.getGameMode() !== GameMode.Creative) {
    const inv = player.getComponent("minecraft:inventory")?.container, it = inv?.getItem(player.selectedSlotIndex);
    if (it) { if (it.amount > 1) { it.amount -= 1; inv.setItem(player.selectedSlotIndex, it); } else inv.setItem(player.selectedSlotIndex, undefined); }
  }
  mech.dimension.playSound("dye.use", mech.location, { volume: 2, pitch: 0.9 });
  mech.dimension.spawnParticle("minecraft:large_explosion", add(mech.location, { x: 0, y: 6, z: 0 }));
  player.onScreenDisplay.setActionBar(v === 0 ? "도색을 벗겨 회색으로" : v === 1 ? "원작 도색으로 되돌렸습니다" : `도색: ${DYE_KO[v - 2]}`);
}
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const { player, target } = ev;
  if (!target.typeId.startsWith("gundam:") || !MECHS[idOf(target)]) return;
  const pv = ev.itemStack ? paintOf(ev.itemStack.typeId) : undefined;
  if (pv !== undefined) { ev.cancel = true; system.run(() => paint(player, target, pv)); return; }
  if (player.isSneaking) return;
  if (target.getComponent("minecraft:rideable")?.getRiders().length || tfOf(target) !== 0 || !grounded(target) || MECHS[idOf(target)].ship) return; // 공중이나 변신 상태에서는 바로 탄다
  ev.cancel = true;
  if (!busy(target)) system.run(() => { if (!startLift(player, target, true)) target.getComponent("minecraft:rideable")?.addRider(player); });
});

// ---------- 무장 ----------
/** 조종사가 보는 곳 */
function aim(player, mech) {
  const from = player.getHeadLocation(), dir = player.getViewDirection();
  const hit = player.dimension.getEntitiesFromRay(from, dir, { maxDistance: 128, excludeFamilies: FX }).find((h) => h.entity.id !== mech.id && h.entity.id !== player.id);
  if (hit) return add(hit.entity.location, { x: 0, y: 0.8, z: 0 });
  const b = player.dimension.getBlockFromRay(from, dir, { maxDistance: 128 });
  return b ? add(b.block.location, b.faceLocation) : add(from, dir, 128);
}
/** 총구: 조준되는 부위는 어깨(pv)를 중심으로 시선 각도만큼 돌린다 */
function muzzles(mech, player, d) {
  const rot = player.getRotation(), t = tfOf(mech) === 2 && d.mt;
  return (t || d.m || [[0, 15, 3]]).map((p) => {
    if (t || !d.pv) return place(mech.location, rot.y, p);
    const a = rad(Math.max(d.lo, Math.min(d.hi, rot.x))), c = Math.cos(a), s = Math.sin(a), y = p[1] - d.pv[1], z = p[2] - d.pv[2];
    return place(mech.location, rot.y, [p[0], d.pv[1] + y * c - z * s, d.pv[2] + y * s + z * c]);
  });
}
/** 쏠 때 이펙트: 색(16진수)과 크기를 넘겨 우리 파티클(gundam:muzzle, spark, smoke, trail, ring)을 띄운다 */
const HOT = "FFC860"; // 실탄·로켓 불꽃 색
function pfx(dim, name, at, hex, size) {
  try {
    const v = new MolangVariableMap(), n = parseInt(hex, 16);
    v.setColorRGB("variable.color", { red: ((n >> 16) & 255) / 255, green: ((n >> 8) & 255) / 255, blue: (n & 255) / 255 });
    v.setFloat("variable.size", size);
    dim.spawnParticle("gundam:" + name, at, v);
  } catch { /* 불러오지 않은 구역 */ }
}
function muzzleFx(mech, kind, at) {
  const m = MECHS[idOf(mech)], K = m?.K ?? 1, model = KIND[kind][0], dim = mech.dimension, big = KIND[kind][1];
  if (model === "shot_beam") {
    const col = m?.bc ?? "FF4AA8";
    pfx(dim, "muzzle", at, col, (1.2 + big * 0.35) * K);
    pfx(dim, "spark", at, col, (0.8 + big * 0.2) * K);
    if (big >= 4) pfx(dim, "ring", at, col, 2.5 * K);
  } else if (model === "shot_rocket") {
    pfx(dim, "muzzle", at, HOT, 1.4 * K);
    pfx(dim, "smoke", at, HOT, 1.6 * K);
    pfx(dim, "spark", at, HOT, 0.8 * K);
  } else {
    pfx(dim, "muzzle", at, HOT, 0.7 * K);
    if (Math.random() < 0.5) pfx(dim, "spark", at, HOT, 0.5 * K);
    if (Math.random() < 0.3) pfx(dim, "smoke", at, HOT, 0.6 * K);
  }
}
function shoot(mech, player, kind, from, target, damage) {
  const dir = unit(sub(target, from)), model = KIND[kind][0], e = mech.dimension.spawnEntity("gundam:" + model, from);
  e.setProperty("gundam:yaw", (Math.atan2(dir.x, dir.z) * 180) / Math.PI);
  e.setProperty("gundam:pitch", (-Math.asin(dir.y) * 180) / Math.PI);
  if (model === "shot_beam") e.setProperty("gundam:skin", MECHS[idOf(mech)].beam);
  shots.push({ e, dir, kind, damage, mech: mech.id, player: player.id, left: 128, at: from, col: model === "shot_beam" ? MECHS[idOf(mech)].bc ?? "FF4AA8" : HOT, K: MECHS[idOf(mech)].K ?? 1 });
}
/** 폭발: 지형 파괴를 켰을 때만 진짜 폭발, 아니면 연출만. 대미지는 표대로 직접 준다 */
function explode(dim, at, radius, source) {
  if (radius >= 3 && world.getDynamicProperty("terrain") === true) dim.createExplosion(at, radius, { breaksBlocks: true, causesFire: false, source });
  else dim.spawnParticle(radius >= 3 ? "minecraft:huge_explosion_emitter" : "minecraft:large_explosion", at);
}
const near = (dim, at, r, ...skip) => dim.getEntities({ location: at, maxDistance: r, excludeFamilies: FX, excludeTypes: ["minecraft:item", "minecraft:xp_orb"] }).filter((e) => !skip.includes(e.id));
const lastHit = new Map(), knock = new Map(), downUntil = new Map();
const isDown = (mech) => (downUntil.get(mech.id) ?? 0) > system.currentTick;
function hurt(target, amount, source, at) {
  if (!target.isValid) return;
  if (at) lastHit.set(target.id, { at, t: system.currentTick });
  const left = soak(target, amount);
  if (left > 0) target.applyDamage(left, { cause: EntityDamageCause.entityAttack, damagingEntity: source });
}
function flyShots() {
  for (let i = shots.length - 1; i >= 0; i--) {
    const s = shots[i], rocket = KIND[s.kind][0] === "shot_rocket", step = rocket ? 3 : 8, boom = KIND[s.kind][1];
    if (!s.e.isValid) { shots.splice(i, 1); continue; }
    const dim = s.e.dimension, src = world.getEntity(s.mech);
    let hit, who;
    try {
      const h = dim.getEntitiesFromRay(s.at, s.dir, { maxDistance: step, excludeFamilies: FX }).find((q) => q.entity.id !== s.mech && q.entity.id !== s.player);
      const b = dim.getBlockFromRay(s.at, s.dir, { maxDistance: step });
      const bl = b ? add(b.block.location, b.faceLocation) : undefined;
      if (h && (!bl || h.distance <= len(sub(bl, s.at)))) { hit = add(s.at, s.dir, h.distance); who = h.entity; } else if (bl) hit = bl;
    } catch { s.left = 0; } // 불러오지 않은 구역
    if (blocked(s, dim, step)) { s.e.remove(); shots.splice(i, 1); continue; }
    if (hit) {
      if (who) hurt(who, s.damage, src, hit);
      if (boom >= 3) for (const e of near(dim, hit, boom, s.mech, s.player, who?.id)) hurt(e, Math.ceil(s.damage / 2), src, hit);
      if (boom) { explode(dim, hit, boom, src); sound(dim, boom >= 3 ? "explosion" : "beam_hit", hit, boom >= 3 ? 8 : 4); }
      else dim.spawnParticle("minecraft:critical_hit_emitter", hit);
      if (!rocket) { pfx(dim, "muzzle", hit, s.col, (boom ? 1.6 + boom * 0.4 : 0.6) * s.K); pfx(dim, "spark", hit, s.col, (boom ? 1.2 : 0.5) * s.K); }
      try { for (const w of dim.getEntities({ location: hit, maxDistance: 2 + boom * 1.5, families: ["gundam_wreck"] })) { const q = sub(w.location, hit), l = Math.max(0.5, len(q)); w.applyImpulse({ x: (q.x / l) * (0.3 + boom * 0.15), y: 0.25 + boom * 0.08, z: (q.z / l) * (0.3 + boom * 0.15) }); } } catch { /* 불러오지 않은 구역 */ } // 맞은 잔해는 튄다
      s.left = 0;
    }
    s.left -= step;
    if (s.left <= 0) { s.e.remove(); shots.splice(i, 1); continue; }
    if (rocket) pfx(dim, "smoke", s.at, HOT, 0.7 * s.K); // 궤적: 빔·실탄은 빛나는 꼬리, 로켓은 연기
    else for (let q = 0; q < step; q += KIND[s.kind][0] === "shot_beam" ? 2.5 : 4) pfx(dim, "trail", add(s.at, s.dir, q), s.col, (KIND[s.kind][0] === "shot_beam" ? 0.35 + boom * 0.08 : 0.18) * s.K);
    s.at = add(s.at, s.dir, step);
    s.e.teleport(s.at);
  }
}
function strike(mech, player, d) {
  if (!mech.isValid || !player.isValid) return;
  const m = MECHS[idOf(mech)], rot = player.getRotation(), a = rad(Math.max(-60, Math.min(30, rot.x))), [ds, r] = REACH[d.k];
  for (const q of ds) {
    const at = place(mech.location, rot.y, [0, (9.3 - Math.sin(a) * q) * m.K, Math.cos(a) * q * m.K]);
    for (const e of near(mech.dimension, at, r * m.K, mech.id, player.id)) hurt(e, d.d, mech, at);
    if (d.k === "flame") mech.dimension.spawnParticle("minecraft:mobflame_emitter", at);
  }
}
function fire(player, mech, slot) {
  const st = state.get(mech.id), d = MECHS[idOf(mech)]?.w[String(slot)], t = tfOf(mech);
  if (!st || !d || t === 1 || t === 3 || isDown(mech)) return;
  const now = system.currentTick, dim = mech.dimension;
  if ((st.cd[slot] ?? 0) > now) { st.want = slot; return; } // 식는 중에 누른 것은 기억했다가 쏜다
  st.want = 0;
  st.cd[slot] = now + d.cd;
  if (REACH[d.k]) {
    st.fire = d.k === "flame" ? 4 : 20;
    sound(dim, d.k === "flame" ? "vulcan" : "saber_swing", mech.location, 4, d.k === "melee" ? 1 : 0.8);
    system.runTimeout(() => strike(mech, player, d), d.k === "flame" ? 1 : 6);
  } else if (d.k === "funnel") { st.funnel = 100; sound(dim, "funnel_launch", mech.location); }
  else {
    st.fire = 3;
    const to = aim(player, mech), from = muzzles(mech, player, d), k = KIND[d.k];
    for (const p of from) { shoot(mech, player, d.k, p, to, d.d); muzzleFx(mech, d.k, p); }
    sound(dim, k[2], from[0], 6, k[3]);
  }
  mech.setProperty("gundam:fire", true);
}
function funnels(player, mech, st) {
  if (st.funnel <= 0) return;
  st.funnel--;
  if (st.funnel % 8 || st.funnel > 88) return;
  const m = MECHS[idOf(mech)], a = rad(st.funnel * 47), from = place(mech.location, yawOf(mech), [Math.sin(a) * 11 * m.K, (17 + Math.cos(a) * 7) * m.K, -3 * m.K]);
  const foe = mech.dimension.getEntities({ location: mech.location, maxDistance: 64, families: ["monster"], closest: 1 })[0];
  shoot(mech, player, "rapid", from, foe ? add(foe.location, { x: 0, y: 0.8, z: 0 }) : aim(player, mech), m.df);
  muzzleFx(mech, "rapid", from);
  sound(mech.dimension, "funnel_fire", from);
}
/** 밟기와 착지: 발밑의 대상에게 대미지 */
function trample(mech, player, off, r, damage) {
  const m = MECHS[idOf(mech)], at = place(mech.location, yawOf(mech), [off[0] * m.K, 0.5, off[1] * m.K]);
  for (const e of near(mech.dimension, at, r * m.K, mech.id, player.id)) hurt(e, damage, mech, at);
}

// ---------- 변신, 합체 ----------
function transform(player, mech) {
  const st = state.get(mech.id), m = MECHS[idOf(mech)], t = tfOf(mech);
  if (st && m.form) return changeForm(player, mech, m.form);
  if (!st || !m.tf || t === 1 || t === 3) return;
  mech.setProperty("gundam:tf", t === 0 ? 1 : 3);
  st.tfEnd = system.currentTick + TF_TICKS;
  if (t === 2) dock(mech, st, false);
  front(player, mech, TF_TICKS + 12);
  player.onScreenDisplay.setTitle(" ", { subtitle: "§b" + (t === 0 ? m.tf.name : "인간형"), fadeInDuration: 2, stayDuration: 25, fadeOutDuration: 5 });
}
// 디스트로이 모드가 풀리면 6초 동안 실명: 조종석 디스플레이도 꺼진다 (gundam:dark)
function blackout(player, m) {
  player.addEffect("blindness", 120, { showParticles: false });
  if (!m?.isValid) return;
  setProp(m, "dark", true);
  system.runTimeout(() => { if (m.isValid) setProp(m, "dark", false); }, 120);
}
/** 모습이 바뀌는 변신(디스트로이 모드 등): 같은 자리에 다른 모습의 기체를 세우고 옮겨 탄다. 내구는 비율 그대로 */
function changeForm(player, mech, form, blind = false) {
  const st = state.get(mech.id);
  if (!st || st.swap) return;
  st.swap = true; // 정면 카메라가 자리를 잡은 뒤에 바꾼다
  const open = MECHS[form.to]?.stg ?? 0, close = MECHS[idOf(mech)].stg ?? 0, ok = () => player.isValid && mech.isValid && mechOf(player)?.id === mech.id;
  front(player, mech, open || close ? 66 : 44);
  if (!open && !close) {
    system.runTimeout(() => {
      if (!mech.isValid) return;
      if (!ok()) { st.swap = false; return; }
      const e = swapForm(player, mech, form);
      if (blind) blackout(player, e);
    }, 12);
    return;
  }
  // 디스트로이 모드: 파츠가 발부터 머리까지 차례로 서서히 벌어지며(gundam:stg 1 → n, STEP틱 간격) 몸이 늘어나 완성된다. 풀릴 때는 거꾸로 닫힌다
  const STEP = 4;
  const crack = (e, k) => {
    if (!e.isValid) return;
    setProp(e, "stg", k);
    const at = add(e.location, { x: 0, y: 11 * MECHS[idOf(e)].K, z: 0 });
    try { e.dimension.spawnParticle("minecraft:critical_hit_emitter", at); if (!k) e.dimension.spawnParticle("minecraft:huge_explosion_emitter", at); } catch { /* 불러오지 않은 구역 */ }
    sound(e.dimension, k ? "undock" : "boot", e.location, 6, k ? 0.7 + 0.3 * k / Math.max(open, close) : 1);
  };
  if (open) {
    system.runTimeout(() => {
      if (!ok()) { st.swap = false; return; }
      const e = swapForm(player, mech, form, 1);
      for (let k = 2; k <= open; k++) system.runTimeout(() => crack(e, k), STEP * (k - 1));
      system.runTimeout(() => { crack(e, 0); for (let t = 0; t < 4; t++) system.runTimeout(() => hornFx(e, t), t); }, STEP * open);
    }, 10);
  } else {
    for (let k = close; k >= 1; k--) system.runTimeout(() => { if (ok()) crack(mech, k); }, 10 + STEP * (close - k));
    system.runTimeout(() => {
      if (!mech.isValid) return;
      if (!ok()) { setProp(mech, "stg", 0); st.swap = false; return; }
      const e = swapForm(player, mech, form);
      if (blind) blackout(player, e);
    }, 10 + STEP * close);
  }
}
// 디스트로이 뿔: 마지막에 한 번에 촥 갈라진다. 외뿔 자리에서 양옆 V 자 끝까지 부채꼴 잔상을 몇 틱 남긴다 (t: 0 처음, 갈수록 옅고 끝 쪽만)
function hornFx(e, t) {
  if (!e.isValid) return;
  const K = MECHS[idOf(e)].K, yaw = yawOf(e), dim = e.dimension;
  for (const s of [-1, 1]) for (let a = 90; a >= 30; a -= 6) {
    if (t && a > 90 - 15 * t) continue;
    for (const r of t ? [2.2] : [1.0, 1.6, 2.2]) {
      const q = rad(a), at = place(e.location, yaw, [s * r * Math.cos(q) * K, (21.6 + r * Math.sin(q) * 0.9) * K, 0.9 * K]);
      pfx(dim, "trail", at, t ? "FF7AB0" : "FF3A6A", (t ? 0.25 : 0.4) * K);
    }
  }
  if (!t) for (const s of [-1, 1]) pfx(dim, "spark", place(e.location, yaw, [s * 2.2 * Math.cos(rad(32)) * K, (21.6 + 2.2 * Math.sin(rad(32)) * 0.9) * K, 0.9 * K]), "FFE0F0", 0.9 * K);
}
function swapForm(player, mech, form, stg = 0) {
  const dim = mech.dimension, at = { ...mech.location }, yaw = yawOf(mech), old = mech.getComponent("minecraft:health"), part = old ? old.currentValue / old.effectiveMax : 1;
  const e = dim.spawnEntity("gundam:" + form.to, at);
  e.setRotation({ x: 0, y: yaw });
  faceTo(e, yaw);
  if (stg) e.setProperty("gundam:stg", stg);
  const h = e.getComponent("minecraft:health");
  h?.setCurrentValue(Math.max(1, h.effectiveMax * part));
  stage(e, true);
  release(player, mech);
  mech.remove();
  flash(dim, add(at, { x: 0, y: 12, z: 0 }));
  system.runTimeout(() => { if (player.isValid && e.isValid) e.getComponent("minecraft:rideable")?.addRider(player); }, 2);
  return e;
}
const flash = (dim, at) => { dim.spawnParticle("minecraft:huge_explosion_emitter", at); sound(dim, "boot", at, 8); };
function combine(player, mech) {
  const id = idOf(mech), c = MECHS[id].combo, all = c && MECHS[c.cid]?.combo;
  if (!all || c.role === "member" || tfOf(mech)) return;
  const dim = mech.dimension, at = { ...mech.location }, yaw = yawOf(mech);
  const swap = (types) => { // 첫 번째 기체에 조종사가 옮겨 탄다
    const made = types.map((t, i) => { const e = dim.spawnEntity("gundam:" + t, i ? place(at, yaw, [(i % 2 ? 1 : -1) * 14 * Math.ceil(i / 2), 1, 2]) : at); e.setRotation({ x: 0, y: yaw }); faceTo(e, yaw); return e; });
    flash(dim, add(at, { x: 0, y: 12, z: 0 }));
    system.runTimeout(() => { if (player.isValid && made[0].isValid) made[0].getComponent("minecraft:rideable")?.addRider(player); }, 2);
  };
  if (c.role === "leader") {
    const found = [];
    for (const t of all.members.slice(1)) {
      const e = dim.getEntities({ type: "gundam:" + t, location: at, maxDistance: all.range, closest: 8 }).find((q) => !found.includes(q) && !q.getComponent("minecraft:rideable")?.getRiders().length);
      if (!e) return player.sendMessage(`§b[합체]§r ${all.range}블록 안에 ${all.members.slice(1).map((k) => MECHS[k].ko).join(", ")} 이(가) 있어야 합니다.`);
      found.push(e);
    }
    front(player, mech, 40);
    release(player, mech);
    for (const e of [...found, mech]) e.remove();
    world.sendMessage(`§b[합체]§r §6${all.name}§r 합체!`);
    swap([c.cid]);
  } else {
    front(player, mech, 40);
    release(player, mech);
    mech.remove();
    world.sendMessage(`§b[합체]§r §6${all.name}§r 분리!`);
    swap(all.members);
  }
}

// ---------- 조종 ----------
function solid(dim, p) { try { const b = dim.getBlock(p); return !!b && !b.isAir && !b.isLiquid; } catch { return true; } }
/** 땅에 서 있는지: 엔진 값(isOnGround)이 큰 탈것에서는 믿을 수 없어서 발밑 블록을 직접 본다 (아니면 걸을 때마다 비행 자세와 불꽃이 켜진다) */
function grounded(mech) {
  if (mech.getVelocity().y > 0.25) return false;
  if (mech.isOnGround) return true;
  const l = mech.location, k = 1.4 * (MECHS[idOf(mech)]?.K ?? 1);
  return [[0, 0], [k, 0], [-k, 0], [0, k], [0, -k]].some(([dx, dz]) => solid(mech.dimension, { x: l.x + dx, y: l.y - 0.35, z: l.z + dz }));
}
/** 변신 형태의 이동: 비행은 보는 쪽으로 날고, 지상형은 빠르게 달린다. 점프를 누르면 부스트 */
/** 충돌: 다른 기체 쪽으로는 못 가고 겹치면 밀려난다. 부서진 파편·잔해(gundam_wreck)는 발에 차여 밀려난다 */
function bump(mech, m, d) {
  const at = mech.location, r = 3.2 * m.K;
  for (const o of mech.dimension.getEntities({ location: at, maxDistance: r + 3.2 * 2.6, families: [FAMILY] })) {
    if (o.id === mech.id) continue;
    const R = r + 3.2 * (MECHS[idOf(o)]?.K ?? 1), q = { x: at.x - o.location.x, y: 0, z: at.z - o.location.z }, dist = Math.hypot(q.x, q.z);
    if (dist >= R || Math.abs(at.y - o.location.y) > 20 * m.K) continue;
    const n = dist > 0.01 ? { x: q.x / dist, y: 0, z: q.z / dist } : { x: 1, y: 0, z: 0 }, into = d.x * n.x + d.z * n.z;
    if (into < 0) { d.x -= into * n.x; d.z -= into * n.z; } // 상대 쪽으로 가는 성분을 없앤다
    const push = Math.min(0.35, (R - dist) * 0.15); d.x += n.x * push; d.z += n.z * push;
  }
  if (system.currentTick % 2) return d;
  for (const w of mech.dimension.getEntities({ location: at, maxDistance: 3.6 * m.K, families: ["gundam_wreck"] })) {
    const q = { x: w.location.x - at.x, z: w.location.z - at.z }, dist = Math.max(0.3, Math.hypot(q.x, q.z)), sp = Math.hypot(d.x, d.z);
    try { w.applyImpulse({ x: (q.x / dist) * (0.25 + sp * 0.8), y: 0.12 + sp * 0.2, z: (q.z / dist) * (0.25 + sp * 0.8) }); } catch { /* 불러오지 않은 구역 */ }
  }
  return d;
}
function driveTf(player, mech, m, v, jump, rot) {
  const wet = m.tf.swim && mech.isInWater, sp = (wet ? m.tf.water : m.tf.speed)[jump ? 0 : 1], go = Math.max(-0.4, Math.min(1, v.y || (jump ? 1 : 0))), y = rad(rot.y), p = rad(rot.x), fly = m.tf.fly || wet, h = fly ? Math.cos(p) : 1, side = v.x * sp * 0.4;
  let vy = fly ? -Math.sin(p) * sp * go + 0.08 : Math.max(mech.getVelocity().y, -0.6);
  const dx = -Math.sin(y) * h * sp * go + Math.cos(y) * side, dz = Math.cos(y) * h * sp * go + Math.sin(y) * side, moving = Math.hypot(dx, dz) > 0.05;
  if (!fly && moving) {
    const f = add(mech.location, unit({ x: dx, y: 0, z: dz }), 3.2 * m.K);
    if (solid(mech.dimension, add(f, { x: 0, y: 0.5, z: 0 })) && !solid(mech.dimension, add(f, { x: 0, y: 7.4 * m.K, z: 0 }))) vy = 0.7;
  }
  const d = bump(mech, m, { x: dx, y: vy, z: dz });
  mech.clearVelocity();
  mech.applyImpulse(d);
  setProp(mech, "move", moving ? (m.tf.fly ? 2 : 1) : 0);
  if (moving && !fly && system.currentTick % 6 === 0) trample(mech, player, [0, 2], 4, m.ds);
}
function drive(player, mech) {
  const st = state.get(mech.id), m = MECHS[idOf(mech)], dim = mech.dimension, rot = player.getRotation(), now = system.currentTick;
  let v = player.inputInfo.getMovementVector(), jump = player.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed || st.hop > 0, t = tfOf(mech);
  if (st.hop > 0) st.hop--;
  if (isDown(mech)) { v = { x: 0, y: 0 }; jump = false; } // 쓰러져 있는 동안은 못 움직인다
  if ((t === 1 || t === 3) && now >= st.tfEnd) { t = t === 1 ? 2 : 0; mech.setProperty("gundam:tf", t); }
  const until = cine.get(player.id), inHand = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "", onUnit = inHand === PREFIX + "unit" && unitReady(m, t);
  if (until !== undefined) { if (now < until) { v = { x: 0, y: 0 }; jump = false; } else { cine.delete(player.id); view(player, mech, st.chase); } }
  if (m.dr) { drone(player, mech, st, onUnit ? v : { x: 0, y: 0 }, onUnit && jump); if (onUnit) { v = { x: 0, y: 0 }; jump = false; } }
  if (until === undefined) faceTo(mech, rot.y);
  // 몸통 방향은 탈 때 그대로 둔다: 엔진이 몸통을 시선 쪽으로 돌리면 시선도 같이 돌아 계속 회전하므로, 돌아간 만큼 곧바로 되돌린다 (되돌리면 시선도 같이 되돌아와 상쇄된다)
  const by = mech.getRotation().y;
  if (st.body === undefined) st.body = by;
  else if (Math.abs((((by - st.body) % 360) + 540) % 360 - 180) > 0.5) mech.setRotation({ x: 0, y: st.body });
  mech.setProperty("gundam:pitch", Math.max(-60, Math.min(60, rot.x)));
  const n = Math.hypot(v.x, v.y), moving = n > 0.1, air = !grounded(mech), float = !!m.ship || dim.id === "minecraft:the_end", eq = eqOf(mech);
  if (air && !float && !m.ship && (jump || moving)) { if (eq.fuel > 0) eq.fuel--; else jump = false; } // 날 때 연료를 쓴다, 다 쓰면 오르지 못한다
  else if (eq.fuel < eq.fmax) eq.fuel = Math.min(eq.fmax, eq.fuel + (eq.on ? 2 : 1));
  if (t === 2) driveTf(player, mech, m, v, jump, rot);
  else {
    const k = (m.ship ? 0.8 : air ? SPEED.fly * (eq.on && m.eq?.b ? 1.15 : 1) : SPEED.walk) / Math.max(1, n), c = Math.cos(rad(rot.y)), s = Math.sin(rad(rot.y)); // 앞 = (-s, c), 왼쪽 = (c, s)
    const dx = (v.x * c - v.y * s) * k, dz = (v.x * s + v.y * c) * k;
    let vy = mech.getVelocity().y;
    if (jump) vy = Math.min(0.9, Math.max(vy, 0) + 0.18);
    else if (float) vy = (m.ship || !air ? 0 : 0.08) - (rot.x > 15 && v.y > 0.1 ? Math.sin(rad(rot.x)) * SPEED.fly * v.y : 0); // 함선과 우주: 떠 있고, 아래를 보며 나아가면 내려간다
    else if (air) vy = Math.max(vy, -0.45);
    if (moving && !jump && !float) { // 키의 1/3 높이까지는 걸어서 넘는다
      const f = add(mech.location, unit({ x: dx, y: 0, z: dz }), 3.2 * m.K);
      if (solid(dim, add(f, { x: 0, y: 0.5, z: 0 })) && !solid(dim, add(f, { x: 0, y: 7.4 * m.K, z: 0 }))) vy = 0.6;
    }
    const d = bump(mech, m, { x: dx, y: vy, z: dz });
    mech.clearVelocity();
    mech.applyImpulse(d);
    setProp(mech, "move", air && (jump || moving) ? 2 : moving ? 1 : 0);
    if (moving && !air && !m.ship && now % 13 === 0) { sound(dim, "step", mech.location, 3); st.foot = -st.foot; trample(mech, player, [st.foot * 2, 1.5], 3.2, m.ds); }
  }
  // 1.5초 넘게 떠 있다가 내려앉으면 착지 충격
  if (air && !float) st.fall++;
  else { if (st.fall > 30 && t === 0 && !air) { trample(mech, player, [0, 0], 7, m.dl); sound(dim, "step", mech.location, 8, 0.6); } st.fall = 0; }
  const held = inHand, slot = held.startsWith(PREFIX) ? WEAPONS.indexOf(held.slice(PREFIX.length)) + 1 : 0, guard = held === PREFIX + "shield" && eq.broke <= now, d = m.w[String(slot)];
  if (slot !== st.weapon) { st.weapon = slot; st.want = 0; st.fire = 0; setProp(mech, "fire", false); if (slot === 1) sound(dim, "saber_on", mech.location, 2); }
  setProp(mech, "weapon", slot);
  setProp(mech, "hold", d?.hold ?? 0);
  setProp(mech, "left", d?.left === true);
  setProp(mech, "guard", guard);
  if (guard) mech.addEffect("resistance", 10, { amplifier: 2, showParticles: false });
  if (eq.broke && eq.broke <= now) { eq.broke = 0; eq.sh = eq.smax; sound(dim, "dock", mech.location, 3, 1.4); }
  if (eq.broke <= now && eq.sh < eq.smax && ++eq.sr >= 60) { eq.sr = 0; eq.sh++; }
  if (st.fire > 0 && --st.fire === 0) setProp(mech, "fire", false);
  if (st.want && st.want === slot && (st.cd[slot] ?? 0) <= now) fire(player, mech, slot);
  setProp(mech, "orbit", st.funnel > 0);
  funnels(player, mech, st);
  const hp = mech.getComponent("minecraft:health");
  if (hp && now % 20 === 0 && now - (hurtAt.get(mech.id) ?? -9999) > 300 && hp.currentValue < hp.effectiveMax) hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + hp.effectiveMax / 100)); // 15초 동안 안 맞으면 1초에 1% 회복
  if (now % 10 === 0) stage(mech, false);
  if (m.ntd) {
    psycho(player, mech, st);
    if (st.psy.pw > 0) st.ntdEnd++; // 각성하는 동안에는 시계가 멈춘다
    const rest = st.ntdEnd - now;
    if (rest === 600 || rest === 200) player.onScreenDisplay.setTitle(" ", { subtitle: `§cNT-D 해제까지 ${rest / 20}초`, fadeInDuration: 2, stayDuration: 30, fadeOutDuration: 6 });
    if (rest <= 0 && m.form && !st.swap) { st.ntdEnd = now + 200; changeForm(player, mech, m.form, true); }
  }
  // 구름 위에서 높이가 바뀌면 화면이 떨린다
  if (now % 5 === 0) {
    const dy = Math.abs(mech.location.y - st.lastY);
    st.lastY = mech.location.y;
    if (until === undefined && dim.id === "minecraft:overworld" && mech.location.y > 192 && dy > 0.6 && dy < 40) player.runCommand(`camerashake add @s ${Math.min(0.3, 0.04 + dy * 0.03).toFixed(2)} 0.35 positional`);
  }
  if (now % 4 === 0 && until === undefined) {
    const h = hp, cd = Math.max(0, (st.cd[slot] ?? 0) - now);
    player.onScreenDisplay.setActionBar(`§b${m.ko}${t ? " (" + m.tf.name + ")" : ""}§r  내구 ${Math.ceil(h?.currentValue ?? 0)}/${h?.effectiveMax ?? 0}  ${guard ? "§6방패" : d ? `§6${d.n}§r ` + (cd ? `§7${(cd / 20).toFixed(1)}초` : "§a■") : held === PREFIX + "equip" ? eqText(m, eq, now) : held === PREFIX + "psycho" ? psychoText(st.psy) : onUnit ? `§b${m.dr.n} 조종${st.drone ? "" : " (이동키로 분리)"}` : "§6대기"}  §7연료 §6${Math.round((eq.fuel * 100) / eq.fmax)}%§7  실드 ${eq.broke > now ? "§c파손" : "§b" + eq.sh}`);
  }
}

// ---------- 손상: 그을음과 금 -> 부위 파괴 -> 연기와 불꽃. 잔해는 그대로 남는다 (/scriptevent gundam:clear 로 치운다) ----------
const STAGES = [80, 65, 45, 25, 12]; // 내구 % 가 이만큼 이하면 다음 단계
/** 부위 하나를 잔해로 떨어뜨린다 */
function wreck(mech, part) {
  const m = MECHS[idOf(mech)], j = m.j[part], i = WRECK.indexOf(part);
  if (!j || i < 0) return;
  try {
    const at = place(mech.location, yawOf(mech), j), e = mech.dimension.spawnEntity("gundam:wreck_" + idOf(mech), at), up = Math.min(2.5, 0.9 * m.K);
    e.setProperty("gundam:part", i);
    e.setProperty("gundam:px", -j[0] * 16);
    e.setProperty("gundam:py", (up - j[1]) * 16);
    e.setProperty("gundam:pz", j[2] * 16);
    e.setProperty("gundam:lie", part === "torso" || part === "waist" ? 65 : 85);
    e.setProperty("gundam:roll", Math.random() * 60 - 30);
    e.setRotation({ x: 0, y: yawOf(mech) + Math.random() * 80 - 40 });
    e.applyImpulse({ x: (Math.random() - 0.5) * 0.7, y: 0.25, z: (Math.random() - 0.5) * 0.7 });
    mech.dimension.spawnParticle("minecraft:large_explosion", at);
  } catch { /* 불러오지 않은 구역 */ }
}
/** 연기가 나는 기체 @type {Map<string, any>} */
const burning = new Map();
/** 내구에 맞는 손상 단계로 바꾼다. quiet 이면 잔해 없이 모습만 */
function stage(mech, quiet) {
  const h = mech.getComponent("minecraft:health"), m = MECHS[idOf(mech)];
  if (!h || !m) return;
  const pc = (h.currentValue / h.effectiveMax) * 100, was = Number(mech.getProperty("gundam:dmg") ?? 0), t = STAGES.filter((s) => pc <= s).length, u = STAGES.filter((s) => pc <= s + 8).length;
  const now = t > was ? t : u < was ? t : was; // 되돌아올 때는 8% 더 회복해야 한다
  if (now >= 3) burning.set(mech.id, mech); else burning.delete(mech.id);
  if (now === was) return;
  if (now > was && !quiet) {
    for (let k = was + 1; k <= now; k++) for (const p of m.ls[k - 2] ?? []) wreck(mech, p);
    if (now > 1) sound(mech.dimension, "explosion", mech.location, 5, 1.3);
  }
  mech.setProperty("gundam:dmg", now);
}
function smoke() {
  if (system.currentTick % 8) return;
  for (const [id, e] of burning) {
    if (!e.isValid) { burning.delete(id); continue; }
    const m = MECHS[idOf(e)], g = Number(e.getProperty("gundam:dmg"));
    for (let i = 0; i < g - 2; i++) {
      const at = place(e.location, yawOf(e), [(Math.random() - 0.5) * 5 * m.K, (10 + Math.random() * 8) * m.K, (Math.random() - 0.5) * 3 * m.K]);
      try { e.dimension.spawnParticle("minecraft:campfire_smoke_particle", at); if (g > 3) e.dimension.spawnParticle("minecraft:basic_flame_particle", at); } catch { /* 불러오지 않은 구역 */ }
    }
  }
}

// ---------- 분리 유닛: 8번 아이템을 들고 있으면 이동키가 유닛을 움직인다 ----------
const unitReady = (m, t) => !!m.dr && (!m.dr.tf || t === 2);
const DRONE = 1.15, LEASH = 90;
function drone(player, mech, st, v, up) {
  const m = MECHS[idOf(mech)], t = tfOf(mech), dim = mech.dimension, whole = m.dr.all && !m.dr.tf; // whole: 원래 기체 전체가 따로 나는 형태. 처음부터 나와 있다
  if (st.drone && (!st.drone.isValid || st.drone.dimension.id !== dim.id)) dock(mech, st, true);
  if (!unitReady(m, t)) { if (st.drone) dock(mech, st, false); return; }
  const go = Math.hypot(v.x, v.y) > 0.1 || up;
  if (!st.drone) {
    if (!go && !whole) return;
    try { st.drone = dim.spawnEntity("gundam:dr_" + idOf(mech), place(mech.location, yawOf(mech), whole ? [m.dr.c[0], m.dr.c[1], m.dr.c[2] - 13 * m.K] : m.dr.c)); } catch { return; }
    st.drone.setRotation({ x: 0, y: yawOf(mech) });
    if (!m.dr.all) mech.setProperty("gundam:split", true);
    sound(dim, "undock", mech.location, 4);
  }
  const e = st.drone, home = add(mech.location, { x: 0, y: 10 * m.K, z: 0 }), far = len(sub(e.location, home));
  if (far > LEASH + 70) return dock(mech, st, false);
  if (far > LEASH) { e.teleport(add(e.location, unit(sub(home, e.location)), DRONE * 1.4)); return; }
  if (!go) return;
  const rot = player.getRotation(), d = player.getViewDirection(), y = rad(rot.y), step = add(add({ x: 0, y: up ? DRONE * 0.7 : 0, z: 0 }, d, DRONE * v.y), { x: Math.cos(y), y: 0, z: Math.sin(y) }, DRONE * 0.7 * v.x), to = add(e.location, step);
  if (solid(dim, add(e.location, unit(step), 3.5))) return;
  e.teleport(to, { rotation: { x: 0, y: rot.y } });
  if (system.currentTick % 3 === 0) dim.spawnParticle("minecraft:basic_flame_particle", add(e.location, d, -2));
}
function dock(mech, st, quiet) {
  if (!st.drone) return;
  if (st.drone.isValid) st.drone.remove();
  st.drone = undefined;
  if (!mech.isValid) return;
  if (!MECHS[idOf(mech)].dr.all) mech.setProperty("gundam:split", false);
  if (!quiet) sound(mech.dimension, "dock", mech.location, 4, 1.1);
}
function droneFire(player, mech, st) {
  const now = system.currentTick;
  if (!st.drone?.isValid || st.dcd > now) return;
  st.dcd = now + 9;
  const to = aim(player, mech), from = add(st.drone.location, unit(sub(to, st.drone.location)), 3.5);
  shoot(mech, player, "beam", from, to, MECHS[idOf(mech)].df);
  sound(mech.dimension, "beam_rifle", from, 5, 1.2);
}

// ---------- 사이코 필드 (디스트로이 모드): 방어막, 두 기체 공명, 각성. 감응 ps 와 에너지 pe 는 1점 = 20 ----------
const R1 = 16, R2 = 30, HP1 = 240, HP2 = 1600, LINK = 48;
const centre = (mech) => add(mech.location, { x: 0, y: 10.5 * MECHS[idOf(mech)].K, z: 0 });
const say = (player, a, b) => player.onScreenDisplay.setTitle(a, { subtitle: "§7" + b, fadeInDuration: 3, stayDuration: 30, fadeOutDuration: 8 });
function fieldOn(mech, p, big) {
  if (p.e?.isValid) p.e.remove();
  p.e = undefined;
  p.pf = big ? HP2 : HP1;
  p.r = big ? R2 : R1;
  try { p.e = mech.dimension.spawnEntity("gundam:field", centre(mech)); p.e.setProperty("gundam:size", p.r); p.e.setProperty("gundam:skin", big ? 1 : 0); } catch { /* 불러오지 않은 구역 */ }
  sound(mech.dimension, "barrier", mech.location, 6, big ? 0.6 : 0.8);
}
function fieldOff(mech, st, cool = true) {
  const p = st.psy;
  if (p.e?.isValid) p.e.remove();
  p.e = undefined;
  if (p.pf <= 0) return;
  if (cool) p.pc = p.pr || p.pw ? 900 : 200; // 보통 10초, 공명과 각성 뒤에는 45초 냉각
  if (p.pw && mech.isValid) { p.ps = 400; setProp(mech, "awake", false); }
  p.pf = p.pr = p.px = p.pw = 0;
  p.ready = false;
  if (mech.isValid && cool) sound(mech.dimension, "undock", mech.location, 4, 0.8);
}
function psychoUse(player, mech, st) {
  const p = st.psy, no = (x) => player.onScreenDisplay.setTitle(" ", { subtitle: "§c" + x, fadeInDuration: 0, stayDuration: 20, fadeOutDuration: 5 });
  if (p.pw > 0) return;
  if (p.pf > 0 && p.px >= 160) { // 각성
    p.pw = p.pt = 300;
    p.px = 0;
    p.ps = 2000;
    fieldOn(mech, p, true);
    setProp(mech, "awake", true);
    say(player, "§aAWAKENING", "사이코 프레임 공명");
    return;
  }
  if (p.pf > 0) return fieldOff(mech, st);
  if (p.pc > 0) return no("냉각 중입니다");
  if (p.ps < 800) return no("감응이 40 이상이어야 합니다");
  if (p.pe < 400) return no("에너지가 20 이상이어야 합니다");
  p.pt = 240;
  p.pr = p.px = 0;
  p.ready = false;
  fieldOn(mech, p, false);
  say(player, "§dPSYCHO-FIELD", "방어막 전개");
}
function link(mech, st) {
  const p = st.psy, pl = pilotOf(mech);
  p.pr = 1;
  p.pt = 160;
  p.pe = Math.max(p.pe, 800);
  fieldOn(mech, p, true);
  if (pl) say(/** @type {any} */ (pl), "§aRESONANCE LINK", "두 기체의 방어막이 이어졌습니다");
}
function psycho(player, mech, st) {
  const p = st.psy;
  if (p.pc > 0) p.pc--;
  if (p.ps < 2000) p.ps++;
  if (p.pf <= 0) { p.pe = Math.min(2000, p.pe + 2); return; }
  if (!p.pw) { p.pe -= 4; p.ps = Math.min(2000, p.ps + 2); }
  else {
    p.pw--;
    const h = mech.getComponent("minecraft:health");
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax / 600));
    if (p.pw % 4 === 0) mech.dimension.spawnParticle("minecraft:villager_happy", place(mech.location, 0, [(Math.random() - 0.5) * 8, 4 + Math.random() * 14, (Math.random() - 0.5) * 8]));
  }
  p.pt--;
  if (p.pt <= 0 || p.pe <= 0) return fieldOff(mech, st);
  if (p.e?.isValid) p.e.teleport(centre(mech));
  if (p.pt % 10 === 0) for (const q of mech.dimension.getPlayers({ location: centre(mech), maxDistance: p.r })) q.addEffect("resistance", 20, { amplifier: 3, showParticles: false });
  if (!p.pr && !p.pw && p.ps >= 1600) for (const [id, o] of state) {
    if (id === mech.id || o.psy.pf <= 0 || o.psy.ps < 1600) continue;
    const other = world.getEntity(id);
    if (!other?.isValid || other.dimension.id !== mech.dimension.id || len(sub(other.location, mech.location)) > LINK) continue;
    if (!o.psy.pr && !o.psy.pw) link(other, o);
    link(mech, st);
    break;
  }
  if (p.px < 160) p.px += p.pr ? 3 : p.ps >= 1900 ? 1 : 0;
  if (p.px >= 160 && !p.pw) {
    if (p.pt <= 60) p.pt = 60; // 준비된 뒤에는 고를 시간을 준다 (에너지가 떨어지면 끝난다)
    if (!p.ready) { p.ready = true; p.pe = Math.max(p.pe, 800); say(player, "§aOVERLIMIT SYNC", "8번 칸 사용: 각성"); }
  }
}
/** 방어막이 대신 받고 남은 대미지 */
function soak(mech, amount) {
  const st = state.get(mech.id), p = st?.psy;
  if (!p || !MECHS[idOf(mech)]?.ntd) return amount;
  p.ps = Math.min(2000, p.ps + amount);
  if (p.pf <= 0) return amount;
  p.px = Math.min(160, p.px + amount);
  p.pf -= amount;
  if (p.pf > 0) return 0;
  const left = -p.pf;
  p.pf = 1; // fieldOff 가 냉각을 걸도록
  mech.dimension.spawnParticle("minecraft:huge_explosion_emitter", centre(mech));
  fieldOff(mech, st);
  return left;
}
/** 밖에서 쏜 탄이 방어막에 닿았는지. 안에서 쏜 탄은 그대로 나간다 */
function blocked(s, dim, step) {
  for (const [id, st] of state) {
    const p = st.psy;
    if (p.pf <= 0 || !p.e?.isValid || p.e.dimension.id !== dim.id) continue;
    const c = p.e.location;
    s.free ??= {};
    if (s.free[id] === undefined) s.free[id] = len(sub(s.at, c)) <= p.r;
    if (s.free[id] || len(sub(add(s.at, s.dir, step), c)) > p.r) continue;
    const mech = world.getEntity(id);
    dim.spawnParticle("minecraft:critical_hit_emitter", s.at);
    sound(dim, "barrier", s.at, 4, 1.2);
    if (mech) soak(mech, s.damage);
    return true;
  }
  return false;
}
function psychoText(p) {
  const n = (x) => Math.ceil(x / 20), st = `§7  감응 §a${n(p.ps)}§7  에너지 §b${n(p.pe)}`;
  if (p.pw) return `§aAWAKENING ${n(p.pw)}초  §7방어막 ${Math.ceil(p.pf)}`;
  if (p.pf > 0) return (p.px >= 160 ? "§a사용: 각성" : p.pr ? "§aRESONANCE" : "§dPSYCHO-FIELD") + `  §7방어막 ${Math.ceil(p.pf)}` + st;
  return (p.pc ? `§7냉각 ${n(p.pc)}초` : "§dSTANDBY") + st;
}

// ---------- 우주: 높이 300 을 넘으면 엔드의 하늘로, 거기서 바닥 아래로 내려가면 지상으로 ----------
/** 차원을 넘는 중: 사람이 먼저 가고, 도착한 곳이 불러와지면 같은 기체를 다시 세워 태운다. 다시 접속해도 이어진다 */
function warp(player, mech, dimId, to) {
  const h = mech.getComponent("minecraft:health"), st = state.get(mech.id), w = { id: idOf(mech), part: h ? h.currentValue / h.effectiveMax : 1, dim: dimId, to, yaw: yawOf(mech), left: st ? st.ntdEnd - system.currentTick : NTD_TICKS };
  cine.delete(player.id);
  release(player, mech);
  player.setDynamicProperty("warp", JSON.stringify(w));
  mech.remove();
  player.addEffect("slow_falling", 200, { showParticles: false });
  player.addEffect("resistance", 200, { amplifier: 4, showParticles: false });
  player.teleport(to, { dimension: world.getDimension(dimId) });
}
function warping(player) {
  const raw = player.getDynamicProperty("warp");
  if (typeof raw !== "string") return false;
  const w = JSON.parse(raw), dim = world.getDimension(w.dim);
  if (player.dimension.id !== dim.id || len(sub(player.location, w.to)) > 12) { if (system.currentTick % 10 === 0) player.teleport(w.to, { dimension: dim }); return true; }
  let e;
  try { if (dim.getBlock(w.to)) e = dim.spawnEntity("gundam:" + w.id, w.to); } catch { /* 아직 불러오는 중 */ }
  if (!e) return true;
  player.setDynamicProperty("warp", undefined);
  e.setRotation({ x: 0, y: w.yaw });
  faceTo(e, w.yaw);
  e.setDynamicProperty("ntdLeft", w.left);
  const h = e.getComponent("minecraft:health");
  h?.setCurrentValue(Math.max(1, h.effectiveMax * w.part));
  stage(e, true);
  e.getComponent("minecraft:rideable")?.addRider(player);
  return true;
}
/** 도착할 곳: 드래곤이 사는 가운데 섬과 시설 안을 피한다 */
function spaceSpot(x, z) {
  const wrap = (v) => ((((v + 700) % 1400) + 1400) % 1400) - 700, r0 = { x: wrap(x), z: wrap(z) }, r = Math.hypot(r0.x, r0.z), k = r < 190 ? 190 / Math.max(r, 1) : 1, p = { x: r < 1 ? 190 : r0.x * k, y: 128, z: r0.z * k };
  for (const s of SITES) if (gap(p.x, s.o[0], s.s[0]) < 10 && gap(p.z, s.o[2], s.s[2]) < 10) p.z = s.o[2] + s.s[2] + 26;
  return p;
}
function warpCheck(player, mech) {
  const l = mech.location;
  if (state.get(mech.id)?.swap) return;
  if (mech.dimension.id === "minecraft:overworld" && l.y > SPACE_UP) {
    warp(player, mech, "minecraft:the_end", spaceSpot(l.x, l.z));
    player.onScreenDisplay.setTitle("§f우주", { subtitle: "§7아래를 보며 나아가면 내려갑니다", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
  } else if (mech.dimension.id === "minecraft:the_end" && l.y < SPACE_DOWN) warp(player, mech, "minecraft:overworld", { x: l.x, y: SPACE_UP - 12, z: l.z });
}

// ---------- 우주시설과 행성: 가까이 가면 기둥(16x16)마다 한 번씩 짓는다 ----------
/** @type {{ s: any, key: string, at: number }[]} */
const jobs = [];
/** @type {Record<string, number>} */
const DIGIT = Object.fromEntries([...KEYS].map((c, i) => [c, i]));
const doneOf = (s) => String(world.getDynamicProperty("site_" + s.id) ?? "");
const gap = (v, o, n) => Math.max(o - v, v - o - n, 0);
/** 다 지은 기둥을 적어 둔다 */
function mark(s, key) {
  const all = Object.keys(s.c), i = all.indexOf(key), d = doneOf(s).padEnd(all.length, "0");
  world.setDynamicProperty("site_" + s.id, d.slice(0, i) + "1" + d.slice(i + 1));
}
/** @type {Map<string, string>} */
const seen = new Map();
function lookSites() {
  const end = world.getDimension("the_end");
  for (const p of end.getPlayers()) {
    const l = p.location;
    let here = "";
    for (const s of SITES) {
      if (gap(l.x, s.o[0], s.s[0]) > 160 || gap(l.z, s.o[2], s.s[2]) > 160) continue;
      if (gap(l.x, s.o[0], s.s[0]) < 40 && gap(l.z, s.o[2], s.s[2]) < 40) here = s.id;
      const d = doneOf(s);
      Object.keys(s.c).forEach((key, i) => {
        if (d[i] === "1" || jobs.some((j) => j.s === s && j.key === key)) return;
        const [cx, cz] = key.split(",").map(Number);
        try { if (end.getBlock({ x: s.o[0] + cx * 16 + 8, y: s.o[1] + 1, z: s.o[2] + cz * 16 + 8 })) jobs.push({ s, key, at: 0 }); } catch { /* 불러오지 않은 구역 */ }
      });
    }
    if (here && seen.get(p.id) !== here) { const s = SITES.find((q) => q.id === here); p.onScreenDisplay.setTitle("§b" + s.ko, { subtitle: "§7" + s.un, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 }); }
    seen.set(p.id, here);
  }
}
function sites() {
  if (system.currentTick % 20 === 0) { lookSites(); lookRocks(); }
  const t0 = Date.now(), end = world.getDimension("the_end");
  buildRocks(t0);
  while (jobs.length && Date.now() - t0 < 10) { // 한 틱에 10ms 까지만
    const j = jobs[0], str = j.s.c[j.key], [cx, cz] = j.key.split(",").map(Number), x = j.s.o[0] + cx * 16, z = j.s.o[2] + cz * 16;
    try {
      for (let k = 0; k < 40 && j.at < str.length; k++, j.at += 6) {
        let n = 0;
        for (let q = 5; q >= 0; q--) n = n * 92 + DIGIT[str[j.at + q]];
        const lo = n % 65536, mid = Math.floor(n / 65536) % 65536, c = Math.floor(n / 4294967296), y0 = j.s.o[1] + (mid & 255);
        end.fillBlocks(new BlockVolume({ x: x + (lo & 15), y: y0, z: z + ((lo >> 8) & 15) }, { x: x + ((lo >> 4) & 15), y: y0 + (mid >> 8), z: z + ((lo >> 12) & 15) }), BLOCKS[c]);
      }
    } catch { jobs.shift(); continue; } // 멀어져서 내려간 구역은 다음에 다시
    if (j.at >= str.length) { mark(j.s, j.key); jobs.shift(); }
  }
}

// ---------- 소행성: 우주(엔드)에서 가까이 가면 96칸 구역마다 몇 개씩 짓는다. 같은 자리는 늘 같은 모양 ----------
const ROCK = 96, STONES = ["minecraft:stone", "minecraft:andesite", "minecraft:tuff", "minecraft:cobblestone", "minecraft:deepslate", "minecraft:stone"], ORES = ["minecraft:coal_ore", "minecraft:iron_ore", "minecraft:copper_ore", "minecraft:deepslate_iron_ore", "minecraft:diamond_ore"];
/** @type {{ key: string, fills: any[], at: number }[]} */
const rockJobs = [];
const rng = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** 구역 하나의 소행성 블록 줄 목록 (비어 있으면 지을 것 없음) */
function rocksOf(cx, cz, end) {
  const r = rng(Math.imul(cx, 73856093) ^ Math.imul(cz, 19349663) ^ 0x5bd1e995), fills = [], n = 1 + Math.floor(r() * 4);
  for (let i = 0; i < n; i++) {
    const big = r() < 0.12, R = big ? 9 + r() * 5 : 2.5 + r() * 5, x = Math.floor(cx * ROCK + 8 + r() * (ROCK - 16)), z = Math.floor(cz * ROCK + 8 + r() * (ROCK - 16)), y = Math.floor(40 + r() * 190), ry = R * (0.6 + r() * 0.3), wob = r() * 6.28, stone = STONES[Math.floor(r() * STONES.length)];
    if (Math.hypot(x, z) < 220) continue; // 드래곤이 사는 가운데 섬
    if (SITES.some((s) => gap(x, s.o[0], s.s[0]) < R + 24 && gap(z, s.o[2], s.s[2]) < R + 24 && gap(y, s.o[1], s.s[1]) < R + 24)) continue; // 시설과 행성
    if ([...end.getPlayers(), ...end.getEntities({ families: [FAMILY] })].some((e) => len(sub(e.location, { x, y, z })) < R + 30 * (MECHS[idOf(e)]?.K ?? 0.3))) continue; // 누가 있는 자리에는 짓지 않는다
    for (let dy = -Math.floor(ry); dy <= Math.floor(ry); dy++) {
      const rr = R * Math.sqrt(Math.max(0, 1 - (dy / ry) ** 2)) * (0.85 + 0.18 * Math.sin(wob + dy * 0.9));
      for (let dx = -Math.floor(rr); dx <= Math.floor(rr); dx++) {
        const dz = Math.floor(Math.sqrt(Math.max(0, rr * rr - dx * dx)) * (0.9 + 0.12 * Math.cos(wob + dx * 1.3)));
        if (dz < 0) continue;
        const ore = r() < 0.06 ? ORES[Math.floor(r() * r() * ORES.length)] : stone;
        fills.push([x + dx, y + dy, z - dz, x + dx, y + dy, z + dz, ore]);
      }
    }
  }
  return fills;
}
function lookRocks() {
  const end = world.getDimension("the_end");
  for (const p of end.getPlayers()) {
    const px = Math.floor(p.location.x / ROCK), pz = Math.floor(p.location.z / ROCK);
    for (let cx = px - 2; cx <= px + 2; cx++) for (let cz = pz - 2; cz <= pz + 2; cz++) {
      const key = `rock_${cx}_${cz}`;
      if (world.getDynamicProperty(key) || rockJobs.some((j) => j.key === key)) continue;
      try { if (!end.getBlock({ x: cx * ROCK + ROCK / 2, y: 100, z: cz * ROCK + ROCK / 2 })) continue; } catch { continue; } // 아직 불러오지 않은 구역
      rockJobs.push({ key, fills: rocksOf(cx, cz, end), at: 0 });
    }
  }
}
function buildRocks(t0) {
  const end = world.getDimension("the_end");
  while (rockJobs.length && Date.now() - t0 < 10) {
    const j = rockJobs[0];
    try { for (let k = 0; k < 60 && j.at < j.fills.length; k++, j.at++) { const f = j.fills[j.at]; end.fillBlocks(new BlockVolume({ x: f[0], y: f[1], z: f[2] }, { x: f[3], y: f[4], z: f[5] }), f[6]); } }
    catch { rockJobs.shift(); continue; } // 멀어져서 내려간 구역은 다음에 다시
    if (j.at >= j.fills.length) { world.setDynamicProperty(j.key, true); rockJobs.shift(); }
  }
}

// ---------- 어깨 받침: 플레이어가 기체 어깨 위에 설 수 있게 (자바의 보이지 않는 셜커와 같은 자리). 몸 충돌 상자는 받침보다 낮다 ----------
const decks = new Map(); // 기체 id -> 받침 엔티티들
let deckTick = 0;
function runDecks() {
  const dims = new Set(world.getPlayers().map((p) => p.dimension.id)), live = new Set();
  for (const id of dims) {
    const dim = world.getDimension(id);
    for (const mech of dim.getEntities({ families: [FAMILY] })) {
      const m = MECHS[idOf(mech)];
      if (!m?.dk) continue;
      live.add(mech.id);
      let list = (decks.get(mech.id) ?? []).filter((e) => e.isValid);
      if (list.length < m.dk.length) { // 다시 불러온 세계: 남아 있는 받침을 찾고, 모자라면 만든다
        const old = dim.getEntities({ type: "gundam:deck", location: mech.location, maxDistance: 40 }).filter((e) => e.getDynamicProperty("p") === mech.id);
        list = old.slice(0, m.dk.length);
        old.slice(m.dk.length).forEach((e) => e.remove());
        while (list.length < m.dk.length) {
          const e = dim.spawnEntity("gundam:deck", mech.location);
          e.setDynamicProperty("p", mech.id);
          e.triggerEvent("gundam:s" + Math.max(1, Math.min(8, Math.ceil(m.dk[list.length][3]))));
          list.push(e);
        }
        decks.set(mech.id, list);
      }
      const hide = tfOf(mech) !== 0 || mech.getProperty("gundam:down") === true, yaw = yawOf(mech);
      list.forEach((e, i) => {
        const d = m.dk[i], at = hide ? { x: mech.location.x, y: mech.location.y - 40, z: mech.location.z } : place(mech.location, yaw, [d[0], d[1] - 0.5, d[2]]);
        if (len(sub(e.location, at)) > 0.01) e.teleport(at);
      });
    }
  }
  if (++deckTick % 100) return; // 가끔: 주인 없는 받침 치우기
  for (const [k, list] of decks) if (!live.has(k)) { list.forEach((e) => e.isValid && e.remove()); decks.delete(k); }
  for (const id of dims) for (const e of world.getDimension(id).getEntities({ type: "gundam:deck" })) { const p = e.getDynamicProperty("p"); if (!p || !world.getEntity(String(p))) e.remove(); }
}

system.runInterval(() => {
  runDecks();
  for (const player of world.getPlayers()) {
    const mech = mechOf(player), known = player.getDynamicProperty("mech");
    if (warping(player)) continue;
    if (!mech && cine.has(player.id) && !inCine(player)) { cine.delete(player.id); player.camera.clear(); }
    if (mech && pilotOf(mech)?.id === player.id) {
      if (known !== mech.id) { if (known) leave(player); board(player, mech); }
      else if (!state.has(mech.id)) { state.set(mech.id, newState(player)); view(player, mech, false); }
      drive(player, mech);
      if (mech.isValid) warpCheck(player, mech);
    } else if (known) {
      // 휴대폰: 탄 채로 점프 버튼을 누르면 엔진이 먼저 내려 버린다. 웅크리기(내리기)가 아니면 바로 다시 태우고 점프로 친다
      const old = world.getEntity(String(known)), st = old && state.get(old.id), ride = old?.getComponent("minecraft:rideable");
      const hop = player.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed && player.inputInfo.getButtonState(InputButton.Sneak) !== ButtonState.Pressed && !player.isSneaking;
      if (hop && st && ride && !ride.getRiders().length && old.dimension.id === player.dimension.id && len(sub(player.location, old.location)) < 40 * MECHS[idOf(old)].K) { ride.addRider(player); st.hop = 8; }
      else leave(player);
    }
  }
  runLifts();
  flyShots();
  smoke();
  sites();
}, 1);

world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  if (!itemStack.typeId.startsWith(PREFIX)) return;
  const mech = mechOf(player), what = itemStack.typeId.slice(PREFIX.length);
  if (!mech) return cleanHotbar(player);
  if (what === "view") { const st = state.get(mech.id); if (st) view(player, mech, (st.chase = !st.chase)); return; }
  if (what === "tf") return transform(player, mech);
  if (what === "combo") return combine(player, mech);
  const st = state.get(mech.id);
  if (st && what === "psycho") return psychoUse(player, mech, st);
  if (st && what === "unit") return droneFire(player, mech, st);
  if (what === "equip") return eqUse(player, mech);
  const slot = WEAPONS.indexOf(what) + 1;
  if (slot) fire(player, mech, slot);
});
// 피격 반응: 맞은 부위가 움찔 (gundam:hit 1 머리 2 왼팔 3 오른팔 4 왼다리 5 오른다리 6 몸통), 짧은 시간에 최대 체력 1/4 이상 맞으면 뒤로 쓰러졌다 일어난다
function react(e, dmg) {
  const m = MECHS[idOf(e)], h = e.getComponent("minecraft:health");
  if (!m || m.ship || m.ntd || tfOf(e) > 0 || isDown(e) || !h) return;
  const now = system.currentTick, k = knock.get(e.id) ?? { v: 0, t: now }, v = Math.max(0, k.v - (now - k.t) * h.effectiveMax * 0.0025) + dmg;
  knock.set(e.id, { v, t: now });
  if (v >= h.effectiveMax / 4) return fall(e);
  const lh = lastHit.get(e.id), K = m.K, yaw = yawOf(e);
  let g = 6;
  if (lh && now - lh.t < 3) {
    const d = sub(lh.at, e.location), c = Math.cos(rad(yaw)), s = Math.sin(rad(yaw)), x = (d.x * c + d.z * s) / K, y = d.y / K;
    g = y > 19.5 ? 1 : y < 11.5 ? (x > 0 ? 4 : 5) : Math.abs(x) > 3.2 ? (x > 0 ? 2 : 3) : 6;
  }
  setProp(e, "hit", g);
  system.runTimeout(() => { if (e.isValid) setProp(e, "hit", 0); }, 7);
}
function fall(e) {
  knock.delete(e.id);
  downUntil.set(e.id, system.currentTick + 50);
  setProp(e, "hit", 0);
  setProp(e, "down", true);
  const K = MECHS[idOf(e)].K, dim = e.dimension;
  sound(dim, "explosion", e.location, 3, 0.6);
  pilotOf(e)?.onScreenDisplay.setActionBar("§c기체가 쓰러졌다!");
  system.runTimeout(() => { if (!e.isValid) return; try { dim.spawnParticle("minecraft:huge_explosion_emitter", add(e.location, { x: 0, y: 0.5, z: -6 * K })); } catch { /* 불러오지 않은 구역 */ } }, 8);
  system.runTimeout(() => { if (e.isValid) { setProp(e, "down", false); sound(dim, "dock", e.location, 3, 0.7); } }, 38);
}
// 피격 시각, 손상 경고, 파괴
const hurtAt = new Map();
world.afterEvents.entityHurt.subscribe(({ hurtEntity: e, damage }) => {
  if (!MECHS[e.typeId.replace("gundam:", "")]) return;
  hurtAt.set(e.id, system.currentTick);
  if (e.getProperty("gundam:guard") === true) {
    const q = eqOf(e), pl = pilotOf(e);
    if (q.broke <= system.currentTick && --q.sh <= 0) {
      q.sh = 0; q.broke = system.currentTick + 200; setProp(e, "guard", false);
      sound(e.dimension, "explosion", e.location, 4, 1.6);
      pl?.onScreenDisplay.setTitle(" ", { subtitle: "§c실드 파손: 10초 동안 막지 못함", fadeInDuration: 0, stayDuration: 25, fadeOutDuration: 10 });
    }
    q.sr = 0;
  }
  const h = e.getComponent("minecraft:health"), p = pilotOf(e);
  if (h && h.currentValue > 0) {
    const kept = damage - soak(e, damage); // 스크립트가 아닌 공격도 방어막이 대신 받는다
    if (kept > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + kept));
    stage(e, false);
    react(e, damage);
  }
  if (h && p && h.currentValue > 0 && h.currentValue <= h.effectiveMax * 0.3) p.onScreenDisplay.setTitle(" ", { subtitle: "§c경고: 기체 손상 심각", fadeInDuration: 0, stayDuration: 15, fadeOutDuration: 5 });
});
world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  const m = MECHS[e.typeId.replace("gundam:", "")];
  if (!m) return;
  hurtAt.delete(e.id);
  const lost = m.ls.slice(0, Math.max(0, Number(e.getProperty("gundam:dmg") ?? 0) - 1)).flat(); // 남은 부위가 모두 잔해가 되어 그대로 남는다
  for (const p of WRECK) if (m.j[p] && !lost.includes(p)) wreck(e, p);
  burning.delete(e.id);
  system.run(() => { if (e.isValid) e.remove(); });
  for (const y of [3, 9, 16]) e.dimension.spawnParticle("minecraft:huge_explosion_emitter", add(e.location, { x: 0, y: y * m.K, z: 0 }));
  sound(e.dimension, "explosion", e.location, 8);
  for (const p of world.getPlayers()) if (p.getDynamicProperty("mech") === e.id) {
    p.addEffect("resistance", 120, { amplifier: 4, showParticles: false });
    p.addEffect("slow_falling", 200, { showParticles: false });
    p.sendMessage("§c기체가 파괴되었습니다. 긴급 탈출!");
  }
});
// 기체가 부서지면 보관하던 핫바를 돌려준다
world.beforeEvents.entityRemove.subscribe(({ removedEntity: e }) => {
  if (!MECHS[e.typeId.replace("gundam:", "")]) return;
  const ds = decks.get(e.id);
  if (ds) { decks.delete(e.id); system.run(() => ds.forEach((x) => x.isValid && x.remove())); }
  const box = e.getComponent("minecraft:inventory")?.container, dim = e.dimension, at = { ...e.location }, items = [];
  if (box && e.getDynamicProperty("owner") && (e.getComponent("minecraft:health")?.currentValue ?? 1) <= 0) for (let i = 0; i < box.size; i++) { const it = box.getItem(i); if (it) items.push(it); }
  if (items.length) system.run(() => items.forEach((it) => dim.spawnItem(it, at)));
});
// /scriptevent gundam:terrain on|off : 폭발이 지형을 부수는지     gundam:cine on|off : 변신할 때 정면 카메라
// /scriptevent gundam:clear : 잔해 치우기     gundam:sites : 우주시설 목록     gundam:site <id> : 그 시설로 이동
system.afterEvents.scriptEventReceive.subscribe(({ id, message, sourceEntity }) => {
  const player = /** @type {any} */ (sourceEntity?.typeId === "minecraft:player" ? sourceEntity : undefined);
  if (id === "gundam:cine") { world.setDynamicProperty("cine", message !== "off"); world.sendMessage("정면 카메라: " + (message !== "off" ? "켬" : "끔")); }
  if (id === "gundam:clear") { let n = 0; for (const d of ["overworld", "nether", "the_end"]) for (const e of world.getDimension(d).getEntities({ families: ["gundam_wreck"] })) { e.remove(); n++; } world.sendMessage(`잔해 ${n}개를 치웠습니다`); }
  if (id === "gundam:sites") (player ?? world).sendMessage("§6===== 우주시설 =====§r\n" + SITES.map((s) => `${s.ko} §7${s.un} §b/scriptevent gundam:site ${s.id}§r`).join("\n"));
  if (id === "gundam:site" && player) {
    const s = SITES.find((q) => q.id === message.trim());
    if (!s) return player.sendMessage("§c없는 시설입니다. /scriptevent gundam:sites");
    const to = { x: s.o[0] + s.s[0] / 2, y: 128, z: s.o[2] + s.s[2] + 26 }, mech = mechOf(player);
    if (mech) return warp(player, mech, "minecraft:the_end", to);
    player.addEffect("slow_falling", 400, { showParticles: false });
    player.teleport(to, { dimension: world.getDimension("the_end") });
  }
  if (id === "gundam:terrain") { world.setDynamicProperty("terrain", message === "on"); world.sendMessage("지형 파괴: " + (message === "on" ? "켬" : "끔")); }
});

// ---------- 플레이어용 소형 무장 (자바 모드 nu_blocks:gear_* 와 같은 이름·수치): 빔 라이플·빔 매그넘(우클릭 광선), 바주카(포탄), 빔 사벨·히트 호크(불), 실드(왼손, 웅크리면 막기), 제트팩(가슴) ----------
const GEAR = "gundam:gear_";
/** 광선: 대미지, 대기(틱), 사거리, 꿰뚫는 수, 터짐 반경, 색, 소리 높이 @type {Record<string, any>} */
const GUN = { beam_rifle: { d: 9, cd: 12, r: 64, n: 1, blast: 0, col: "FF6FA8", pitch: 1.35 }, beam_magnum: { d: 24, cd: 40, r: 96, n: 4, blast: 1.6, col: "FF4AA8", pitch: 0.8 } };
const gearCd = new Map(), shells = [];
function wearOut(player, slot) { // 쓸 때마다 내구도 1
  const eq = player.getComponent("minecraft:equippable"), it = eq?.getEquipment(slot), du = it?.getComponent("minecraft:durability");
  if (!it || !du || player.getGameMode() === GameMode.Creative) return;
  if (du.damage + 1 >= du.maxDurability) { eq.setEquipment(slot, undefined); player.dimension.playSound("random.break", player.location); return; }
  du.damage += 1; eq.setEquipment(slot, it);
}
function gearBeam(player, g) {
  const dim = player.dimension, from = player.getHeadLocation(), dir = player.getViewDirection(), wall = dim.getBlockFromRay(from, dir, { maxDistance: g.r, includeLiquidBlocks: false, includePassableBlocks: false });
  const reach = wall ? len(sub(wall.block.location, from)) + 0.5 : g.r;
  let end = add(from, dir, reach), n = 0;
  for (const h of dim.getEntitiesFromRay(from, dir, { maxDistance: reach, excludeFamilies: FX, excludeTypes: ["minecraft:item", "minecraft:xp_orb"] })) {
    if (h.entity.id === player.id || !h.entity.isValid) continue;
    const at = add(from, dir, h.distance); hurt(h.entity, g.d, player, at);
    try { h.entity.setOnFire(2, true); } catch { /* 불이 붙지 않는 것 */ }
    pfx(dim, "spark", at, g.col, 0.5); end = at;
    if (++n >= g.n) break;
  }
  for (let k = 1.2; k < len(sub(end, from)); k += 0.9) pfx(dim, "trail", add(from, dir, k), g.col, 0.35);
  pfx(dim, "muzzle", add(from, dir, 0.9), g.col, 0.5); pfx(dim, "spark", end, g.col, 0.6);
  if (g.blast) explode(dim, end, g.blast, player);
  sound(dim, "beam_rifle", from, 2, g.pitch); if (n) sound(dim, "beam_hit", end, 2, 1.2);
  player.applyKnockback({ x: -dir.x * 0.25, z: -dir.z * 0.25 }, 0.02); // 반동
}
function gearBazooka(player) {
  const from = add(player.getHeadLocation(), player.getViewDirection(), 1), dir = player.getViewDirection();
  shells.push({ dim: player.dimension, at: from, v: { x: dir.x * 1.6, y: dir.y * 1.6, z: dir.z * 1.6 }, owner: player, life: 80 });
  sound(player.dimension, "bazooka", from, 2, 1.3); pfx(player.dimension, "smoke", from, HOT, 0.5);
  player.applyKnockback({ x: -dir.x * 0.5, z: -dir.z * 0.5 }, 0.05);
}
function flyShells() {
  for (let i = shells.length - 1; i >= 0; i--) {
    const s = shells[i]; let hit = --s.life <= 0;
    try {
      for (let k = 0; k < 4 && !hit; k++) { // 한 틱에 4번 나눠 움직이며 부딪힘을 본다
        s.at = add(s.at, s.v, 0.25);
        const b = s.dim.getBlock(s.at);
        if ((b && !b.isAir && !b.isLiquid) || near(s.dim, s.at, 1.2, s.owner.id).length) hit = true;
      }
      s.v.y -= 0.012;
      if (!hit) { pfx(s.dim, "smoke", s.at, HOT, 0.3); s.dim.spawnParticle("minecraft:basic_flame_particle", s.at); continue; }
      for (const e of near(s.dim, s.at, 2.4, s.owner.id)) hurt(e, 10, s.owner.isValid ? s.owner : undefined, s.at);
      explode(s.dim, s.at, 2.4, s.owner.isValid ? s.owner : undefined); sound(s.dim, "explosion", s.at, 3, 1.2);
    } catch { /* 불러오지 않은 구역 */ }
    shells.splice(i, 1);
  }
}
world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  if (!itemStack.typeId.startsWith(GEAR) || mechOf(player)) return;
  const what = itemStack.typeId.slice(GEAR.length), g = GUN[what], cd = g ? g.cd : what === "bazooka" ? 30 : 0;
  if (!cd || (gearCd.get(player.id) ?? 0) > system.currentTick) return;
  gearCd.set(player.id, system.currentTick + cd);
  if (g) gearBeam(player, g); else gearBazooka(player);
  wearOut(player, EquipmentSlot.Mainhand);
});
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity: p, hitEntity: e }) => { // 빔 사벨·히트 호크: 불을 붙인다
  if (p.typeId !== "minecraft:player" || !e.isValid) return;
  const id = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
  if (id !== GEAR + "beam_saber" && id !== GEAR + "heat_hawk") return;
  try { e.setOnFire(id === GEAR + "beam_saber" ? 3 : 5, true); } catch { /* 불이 붙지 않는 것 */ }
  const at = add(e.location, { x: 0, y: 1, z: 0 }); pfx(p.dimension, "spark", at, id === GEAR + "beam_saber" ? "FF6FA8" : "FF9030", 0.5); sound(p.dimension, "saber_hit", at, 1.5, 1.3);
});
function gearTick() {
  flyShells();
  for (const p of world.getAllPlayers()) {
    const eq = p.getComponent("minecraft:equippable"); if (!eq || mechOf(p)) continue;
    if (eq.getEquipment(EquipmentSlot.Offhand)?.typeId === GEAR + "shield" && p.isSneaking) p.addEffect("resistance", 6, { amplifier: 2, showParticles: false }); // 실드를 들고 웅크리면 막는다
    if (eq.getEquipment(EquipmentSlot.Chest)?.typeId !== GEAR + "jetpack") continue;
    const jump = p.inputInfo.getButtonState(InputButton.Jump) === ButtonState.Pressed, mv = p.inputInfo.getMovementVector(), v = p.getVelocity();
    let on = false;
    if (jump) { p.applyKnockback({ x: v.x, z: v.z }, Math.min(0.55, v.y + 0.16)); on = true; } // 점프 = 오르기
    else if (!p.isOnGround && p.isSprinting && mv.y > 0.5) { const d = p.getViewDirection(), h = Math.hypot(d.x, d.z) || 1; p.applyKnockback({ x: (d.x / h) * 1.15, z: (d.z / h) * 1.15 }, Math.max(0, d.y * 0.6)); on = true; } // 공중에서 달리며 앞으로 = 돌진
    if (!p.isOnGround && v.y < -0.5) p.addEffect("slow_falling", 10, { showParticles: false }); // 떨어질 때 부드럽게 내린다
    if (on) {
      const r = rad(p.getRotation().y), back = { x: Math.sin(r) * 0.35, y: 0.9, z: -Math.cos(r) * 0.35 };
      try { p.dimension.spawnParticle("minecraft:basic_flame_particle", add(p.location, back)); if (system.currentTick % 2) pfx(p.dimension, "smoke", add(p.location, back), HOT, 0.25); } catch { /* 불러오지 않은 구역 */ }
      if (system.currentTick % 10 === 0) sound(p.dimension, "jet_loop", p.location, 1, 1.4);
    }
  }
}
system.runInterval(gearTick, 1);
