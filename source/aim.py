# 무기가 바라보는 방향을 따라가게 한다 (ms_engine.py, datapack.py 공용)
# 좌우는 몸이 따라 돈다(mech/steer). 위아래는 시선 각도를 10도씩 13칸으로 나눠, 그 무기를 든 팔을 어깨 중심으로 통째로 돌린다 (점수 nu_ap = 칸 번호)
# 총구: 어깨 위치에 시선 각도로 돌린 마커(nu_mz)를 두고 거기서부터의 거리로 쏘므로 모델과 늘 맞는다
import numpy as np
BINS = list(range(-60, 61, 10)); MID = 6; TAG = '@e[type=marker,tag=nu_mz,limit=1]'
CLAMP = {'h': (-40, 30), 'm': (-60, 30), 'saber': (-50, 30)}      # 머리, 근접 타격, 격투 자세가 움직이는 한계
PIV = {'r': 'uarmR', 'l': 'uarmL', 'h': 'head', 'm': 'uarmR'}
class Aim:
    def __init__(s, g):
        s.g = g; s.M = M = g['M']; s.K = g.get('K', 1) if not callable(g.get('K', 1)) else 1; s.SEAT = g['SEAT']; s.names = {}
        for k in ('rifle', 'rifle_k', 'bazooka', 'bazooka_k', 'saber', 'swing_a', 'swing_b', 'swing_c', 'swing_d'):
            if k[:7] == 'bazooka' and (M.RIGHT[k]['bazooka'].get('hide') or M.MECH == 'sazabi'): continue      # 사자비 3번은 가슴 포
            s.names['r_'+k] = ('r', dict(r=k), CLAMP['saber'] if k[0] == 's' else (-60, 60))
        s.names['l_aim'] = ('l', dict(s='aim'), (-60, 60)); s.names['h_aim'] = ('h', dict(h='mid'), CLAMP['h']); s.names['h_shake'] = ('h', dict(h='shake'), CLAMP['h'])
    def held(s, name, pose):      # 어깨에서 이어지는 부위 (+ 어깨에 멘 바주카)
        M = s.M; pv = PIV[name[0]]; out = []
        for n in M.ORDER:
            p = n
            while p and p != pv: p = pose.get(p, {}).get('p', M.J[p][0])
            if p or (n == 'bazooka' and name.startswith('r_bazooka')): out.append(n)
        return out
    def joint(s, W, n): R, t, _ = W[n]; return R@np.array(s.M.J[n][2], float)+t
    def world(s, name, v, i):      # 몸 변형 v, 각도 칸 i 일 때의 부위별 변환
        M, full = s.M, s.g['full']; side, kw, (lo, hi) = s.names[name]; pv = PIV[side]; B = full(**kw, v=0); W0 = M.world(B); W = dict(M.world(full(**kw, v=v))); S0, Sv = s.joint(W0, pv), s.joint(W, pv); Q = M.rotm(min(hi, max(lo, BINS[i])))
        for n in s.held(name, B): R, t, h = W0[n]; W[n] = (Q@R, Q@(t-S0)+Sv, h)
        return W
    def worlds(s):      # 조종석에서 숨길 범위 계산용: (든 부위만) 모든 자세
        for name in s.names:
            hd = s.held(name, s.g['full'](**s.names[name][1], v=0))
            for v in s.M.BODY:
                for i in range(len(BINS)): W = s.world(name, v, i); yield {n: W[n] for n in hd}
    def at(s, part, p, cmd, kw):      # 총구에서 실행. 조준되는 부위가 아니면 None
        M = s.M; side = 'h' if part == 'head' else 'l' if part in ('uarmL', 'farmL', 'shield') and kw.get('s') == 'aim' else 'r' if 'r_'+kw.get('r', '') in s.names and part in s.held('r_'+kw['r'], s.g['full'](**kw, v=0)) else None
        if not side: return None
        W = M.world(s.g['full'](**kw, v=0)); R, t, _ = W[part]; d = (R@np.array(p, float)+t-s.joint(W, PIV[side]))*s.K; cmd = cmd if cmd.startswith(('run ', 'summon ')) else 'run '+cmd
        return f'function nu:aim/mz_{side}\nexecute at {TAG} positioned ^%.2f ^%.2f ^%.2f {cmd}' % tuple(d)
    def hit(s, y, z, cmd):      # 근접 타격 지점: 원래 (조종석 기준 y, 앞 z) 를 어깨 중심으로 시선만큼 돌린 곳
        S = s.joint(s.M.world(s.g['full'](v=0)), 'uarmR')[1]*s.K-s.SEAT; return f'function nu:aim/mz_m\nexecute at {TAG} rotated as {TAG} positioned ^ ^{y-S:.2f} ^{z:.2f} {cmd}'
    def install(s, tf):
        g, M, fn = s.g, s.M, s.g['fn']; PARTS = {'r': g['RP'], 'l': g['SP'], 'h': ['head']}; DUR = {'rifle': 4, 'bazooka': 4, 'saber': 4, 'rifle_k': 1, 'bazooka_k': 1, 'swing_a': 4, 'swing_b': 3, 'swing_c': 4, 'swing_d': 3, 'aim': 4, 'shake': 1}
        for name, (side, kw, (lo, hi)) in s.names.items():
            for v in M.BODY:
                seen = {}; L = []
                for i, p in enumerate(BINS):
                    q = min(hi, max(lo, p))
                    if q not in seen: seen[q] = i; W = s.world(name, v, i); fn(f'pose/{v}/{name}/{i}', '\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (n, DUR[name[2:]] if side != 'h' or name == 'h_shake' else 4, g['trans'](n, W)) for n in PARTS[side]))
                    L.append(f'execute if score @s nu_ap matches {i} run return run function nu:pose/{v}/{name}/{seen[q]}')
                fn(f'pose/{v}/{name}', '\n'.join(L))
            if name in ('h_aim', 'l_aim'): fn('set/'+name, ('execute if score @s nu_tf matches 1.. run return 0\n' if tf else '')+'\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/{v}/{name}' for v in M.BODY))
        for side, pv in PIV.items():
            lo, hi = CLAMP.get(side, (-60, 60)); base = {'r': dict(r='rifle'), 'l': dict(s='aim')}.get(side, {}); J = lambda v: tuple(s.joint(M.world(g['full'](**base, v=v)), pv)*s.K-[0, s.SEAT, 0])
            fn('aim/mz_'+side, 'kill @e[type=marker,tag=nu_mz]\n'+'\n'.join(f'execute if score @s nu_ln matches {v} at @s rotated ~ 0 positioned ^%.2f ^%.2f ^%.2f run summon marker ~ ~ ~ {{Tags:[nu,nu_mz]}}' % J(v) for v in M.BODY)+'\n'+'\n'.join(f'execute if score @s nu_ap matches {i} at @s rotated ~ {min(hi, max(lo, p))} run rotate {TAG} ~ ~' for i, p in enumerate(BINS)))
        bz = 'if entity @s[tag=nu_bz] ' if tf else ''
        fn('mech/aim', '''scoreboard players set #ap nu_tmp 0
execute if score #p nu_tmp matches 1 store result score #ap nu_tmp run data get entity @a[tag=nu_me,limit=1] Rotation[1] 1
execute if score #p nu_tmp matches 0 if score @s nu_bd matches 1.. run scoreboard players set #ap nu_tmp 30
scoreboard players add #ap nu_tmp 65
scoreboard players set #10 nu_tmp 10
scoreboard players operation #ap nu_tmp /= #10 nu_tmp
execute if score #ap nu_tmp matches ..-1 run scoreboard players set #ap nu_tmp 0
execute if score #ap nu_tmp matches 13.. run scoreboard players set #ap nu_tmp 12
execute if score #ap nu_tmp = @s nu_ap run return 0
scoreboard players operation @s nu_ap = #ap nu_tmp
'''+('execute if score @s nu_tf matches 1.. run return 0\n' if tf else '')+'''execute if score @s nu_lg matches 3 run function nu:set/l_aim
execute if score @s nu_sp matches 1.. run return 0
execute if score @s nu_sw matches 1.. run return 0
execute if score @s nu_rk matches 1.. run return 0
execute if score @s nu_us matches 1 run function nu:set/r_saber
execute if score @s nu_us matches 2 run function nu:set/r_rifle
execute if score @s nu_us matches 4 run function nu:set/r_rifle'''+(f'\nexecute if score @s nu_us matches 3 {bz}run function nu:set/r_bazooka' if 'r_bazooka' in s.names else '')
          +('\n'+'\n'.join(f'execute if score @s nu_us matches {k} if entity @s[tag=nu_r{k}] run function nu:set/r_rifle' for k in (3, 5)) if tf else ''))
        fn('mech/head', 'execute if score @s nu_hs = @s nu_ap run return 0\nscoreboard players operation @s nu_hs = @s nu_ap\nfunction nu:set/h_aim')
def dedupe(s):      # 같은 마커를 연달아 다시 만들지 않는다
    out = []; last = None
    for l in s.splitlines():
        if l.strip().startswith('function nu:aim/mz_'):
            if l.strip() == last: continue
            last = l.strip()
        out.append(l)
    return '\n'.join(out)
