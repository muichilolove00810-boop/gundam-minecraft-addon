# 손상 표현 (ms_engine.py, datapack.py 공용, 잔해는 ms_list.py): 내구가 줄면 그을음과 금 -> 부위 파괴 -> 연기와 불꽃. 회복하면 되돌아온다. 점수 nu_dg 현재 단계, nu_dq 1 이면 조용히 적용
#   그을음과 금은 부위 위에 얹는 얇은 모델(ms_export.py 의 decal)이고, 같은 부위 꼬리표(nu_p_*)를 달아 자세를 그대로 따라간다
#   잔해(ms_deb)는 땅에 떨어진 뒤 그대로 남는다. 치우기: /function ms:debris/clear
try: import numpy as np
except ImportError: np = None      # ms_list.py 는 numpy 없는 파이썬으로 돈다
STAGE = (80, 65, 45, 25, 12); BACK = 8      # 내구 % 가 이만큼 이하면 다음 단계. 되돌아올 때는 BACK 만큼 더 회복해야 한다
DEC = (('hoodR', 'thighL', 'torso'), ('shinR', 'uarmR', 'waist'), ('shinL', 'farmR', 'thighR', 'head'))      # 단계 1, 2, 3 에서 그을리는 부위
WRECK = ('torso', 'waist', 'head', 'hoodL', 'hoodR', 'uarmL', 'uarmR', 'farmL', 'farmR', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR', 'shield', 'rifle', 'bazooka', 'wingL', 'wingR')
def loss(P, arm=False, ship=False):      # 단계 2~5 에서 떨어져 나가는 부위 (왼팔에 무기가 있으면 왼팔은 남긴다)
    c = ['thighL', 'wingL', 'hoodL', 'head'] if ship else ['shield']*('shield' in P)+['farmL']*(not arm)+['wingL', 'hoodL', 'hoodR']; c = [p for p in c if p in P and p != 'head'][:3]
    return [[p] for p in c]+[[]]*(3-len(c))+[['head']]
KID = {'farmL': ['shield'], 'thighL': ['shinL', 'footL']}
def unit(g, base, ids, P, W0, model, dec, arm=False, ship=False):      # base: 함수 자리 ('m/<id>' 또는 'dmg'), model(p): 아이템 모델
    fn, K, SEAT, M = g['fn'], g['K_'], g['SEAT'], g['M']; L = loss(P, arm, ship); gone = set()
    def piece(p, v):      # 부위 하나를 잔해로: 관절 위치에 새 표시 엔티티를 놓고 지금 모양(방향, 크기)을 옮긴다
        R, t, _ = W0[p]; q = (R@np.array(M.J[p][2], float)+t)*K-[0, SEAT, 0]; r = min(4, max(1, round({'torso': 2.5, 'waist': 1.5, 'head': 1.2, 'foot': 1., 'shield': .6, 'rifle': .5}.get(p.rstrip('LR') if p != 'shield' else p, 1.2)*K*(2 if ship else 1))))
        a = 'execute on passengers if entity @s[tag=nu_part,tag=nu_p_%s] '%p
        return f'''execute rotated ~ 0 positioned ^{q[0]:.2f} ^{q[1]:.2f} ^{q[2]:.2f} run summon item_display ~ ~ ~ {{Tags:[ms_deb,ms_fall,ms_dn,ms_r{r},ms_v{v % 4}],teleport_duration:2,view_range:4f,brightness:{{sky:15,block:0}}}}
{a}run data modify entity @e[type=item_display,tag=ms_dn,limit=1] item set from entity @s item
{a}run data modify entity @e[type=item_display,tag=ms_dn,limit=1] transformation.left_rotation set from entity @s transformation.left_rotation
{a}run data modify entity @e[type=item_display,tag=ms_dn,limit=1] transformation.scale set from entity @s transformation.scale
execute as @e[type=item_display,tag=ms_dn] run function ms:debris/new'''
    void = lambda p: f'execute on passengers if entity @s[tag=nu_part,tag=nu_p_{p}] run data modify entity @s item.components."minecraft:item_model" set value "ms:void"'
    boom = lambda p: 'execute rotated ~ 0 positioned ^%.2f ^%.2f ^%.2f run function nu:dmg/boom' % tuple((W0[p][0]@np.array(M.J[p][2], float)+W0[p][1])*K-[0, SEAT, 0])
    for k in range(1, 6):
        out = []
        for p in (DEC[k-1] if k < 4 else ()):
            if p in dec and not any(p in q for q in L[:k-1]): out.append(f'''summon item_display ~ ~ ~ {{Tags:[nu,nu_dec,nu_p_{p},nu_dnw],teleport_duration:2,view_range:4f,brightness:{{sky:15,block:2}},item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"{model('d_'+p)}"}}}}}}
execute on passengers if entity @s[tag=nu_part,tag=nu_p_{p}] run data modify entity @e[type=item_display,tag=nu_dnw,limit=1] transformation set from entity @s transformation
ride @e[type=item_display,tag=nu_dnw,limit=1] mount @s
tag @e[type=item_display,tag=nu_dnw] remove nu_dnw''')
        for p in (L[k-2] if k > 1 else []):
            ps = [q for q in [p]+(KID.get(p, []) if not (ship and p == 'thighL') else []) if q in P and q not in gone]; gone |= set(ps)
            out += [f'execute if score @s nu_dq matches 0 run function nu:{base}/dl{k}']; fn(f'{base}/dl{k}', '\n'.join([boom(p)]+[piece(q, i+k) for i, q in enumerate(ps)]))
            out += [void(q) for q in ps]+[f'execute on passengers if entity @s[tag=nu_dec,tag=nu_p_{q}] run kill @s' for q in ps]
        fn(f'{base}/ds{k}', '\n'.join(out) or 'scoreboard players add @s nu_dg 0')
    fn(f'{base}/dr', '\n'.join(f'execute on passengers if entity @s[tag=nu_part,tag=nu_p_{p}] run data modify entity @s item.components."minecraft:item_model" set value "{model(p)}"' for p in sorted(gone)))
    fn(f'{base}/dw', '\n'.join(piece(p, i) for i, p in enumerate(q for q in WRECK if q in P)))      # 완전히 파괴: 남은 부위가 모두 잔해가 된다 (이미 떨어진 부위는 빈 모델이라 ms:debris/new 가 지운다)
def install(g, base, cd=''):      # base: 'm/$(m)' (공용) 또는 'dmg'
    fn, K, SEAT = g['fn'], g['K_'], g['SEAT']; d = '$' if '$(' in base else ''; ex = g.get('CD', '') if d else ''
    fn('dmg/check', f'''execute if score @s nu_hx matches ..0 run return 0
'''+('execute if score @s nu_tt matches 1.. run return 0\nexecute if entity @s[tag=nu_dron] run return 0\n' if d else '')+f'''scoreboard players set #100 nu_tmp 100
scoreboard players operation #pc nu_tmp = @s nu_hp
scoreboard players operation #pc nu_tmp *= #100 nu_tmp
scoreboard players operation #pc nu_tmp /= @s nu_hx
scoreboard players set #t nu_tmp 0
scoreboard players set #u nu_tmp 0
'''+'\n'.join(f'execute if score #pc nu_tmp matches ..{t} run scoreboard players set #t nu_tmp {i}\nexecute if score #pc nu_tmp matches ..{t+BACK} run scoreboard players set #u nu_tmp {i}' for i, t in enumerate(STAGE, 1))+f'''
execute if score @s nu_dg matches 3.. run function nu:dmg/smoke
execute if score #u nu_tmp < @s nu_dg run function nu:dmg/clear
execute if score #t nu_tmp <= @s nu_dg run return run scoreboard players set @s nu_dq 0
execute rotated ~ 0 run function nu:dmg/up {ex}
scoreboard players set @s nu_dq 0''')
    fn('dmg/up', '\n'.join(f'{d}execute if score @s nu_dg matches ..{k-1} if score #t nu_tmp matches {k}.. run function nu:{base}/ds{k}' for k in range(1, 6))+'\nscoreboard players operation @s nu_dg = #t nu_tmp')
    fn('dmg/clear', f'execute if score @s nu_dg matches ..0 run return 0\nscoreboard players set @s nu_dg 0\nscoreboard players set @s nu_dq 1\nexecute on passengers if entity @s[tag=nu_dec] run kill @s\nfunction nu:dmg/undo {ex}')      # 다음 점검 때 알맞은 단계를 소리 없이 다시 입힌다
    fn('dmg/undo', f'{d}function nu:{base}/dr'); fn('dmg/wreck', f'{d}function nu:{base}/dw')
    fn('dmg/boom', '''particle minecraft:explosion ~ ~ ~ 0.8 0.8 0.8 0 4 force
particle minecraft:large_smoke ~ ~ ~ 1 1 1 0.05 30 force
particle minecraft:electric_spark ~ ~ ~ 0.8 0.8 0.8 0.9 40 force
playsound nu:explosion player @a ~ ~ ~ 1 1.3''')
    fn('dmg/smoke', f'''scoreboard players add @s nu_dt 1
execute if score @s nu_dt matches 5.. run scoreboard players set @s nu_dt 0
execute unless score @s nu_dt matches 0 run return 0
particle minecraft:campfire_cosy_smoke ~ ~{-7*K:.1f} ~ {1.4*K:.1f} {2.5*K:.1f} {1.4*K:.1f} 0.02 2 force
execute if score @s nu_dg matches 4.. run particle minecraft:large_smoke ~ ~{-6*K:.1f} ~ {1.6*K:.1f} {3*K:.1f} {1.6*K:.1f} 0.03 6 force
execute if score @s nu_dg matches 4.. run particle minecraft:flame ~ ~{-8*K:.1f} ~ {1.3*K:.1f} {2.5*K:.1f} {1.3*K:.1f} 0.02 3 force
execute if score @s nu_dg matches 5.. run particle minecraft:electric_spark ~ ~{-3*K:.1f} ~ {1.5*K:.1f} {2*K:.1f} {1.5*K:.1f} 0.6 6 force''')
def lines(name, s):
    if name == 'load': s += '\n'+'\n'.join(f'scoreboard objectives add nu_{o} dummy' for o in ('dg', 'dq', 'dt'))
    if name == 'spawn_init': s += '\n'+'\n'.join(f'scoreboard players set @s nu_{o} 0' for o in ('dg', 'dq', 'dt'))
    if name == 'hp/tick': s = s.replace('\nscoreboard players operation #id', '\nexecute unless score @s nu_hp = @s nu_hx run function nu:dmg/check\nexecute if score @s nu_hp = @s nu_hx if score @s nu_dg matches 1.. run function nu:dmg/clear\nscoreboard players operation #id', 1); assert 'dmg/check' in s
    if name == 'hp/die': s = s.replace('\nfunction nu:mech/remove', '\nexecute rotated ~ 0 run function nu:dmg/wreck @CD_\nfunction nu:mech/remove', 1); assert 'dmg/wreck' in s
    if name in ('form/start', 'drone/out'): s = s.replace('return 0\n', 'return 0\nfunction nu:dmg/clear\n', 1) if s.startswith('execute if score @s nu_tt matches 1.. run return 0\n') else 'function nu:dmg/clear\n'+s
    return s
# ---------- 잔해 (ms 이름공간) ----------
TICK = ['execute as @e[type=item_display,tag=ms_fall] at @s run function ms:debris/fall']
def build(w):
    F = lambda n, s: w(f'ms/function/debris/{n}.mcfunction', s.strip()+'\n')
    F('new', '''tag @s remove ms_dn
execute unless data entity @s item.id run return run kill @s
execute if data entity @s item.components{"minecraft:item_model":"ms:void"} run return run kill @s
data remove entity @s item.components."minecraft:custom_model_data"
scoreboard players set @s ms_ct 0''')
    F('clear', 'execute store result score #n ms_ct run kill @e[type=item_display,tag=ms_deb]\ntellraw @s [{"text":"잔해를 치웠습니다: "},{"score":{"name":"#n","objective":"ms_ct"}},{"text":"개"}]')
    from math import sin, cos, radians
    def lie(a, b): x, y, z, w_ = sin(radians(a/2)), 0, 0, cos(radians(a/2)); q, p = sin(radians(b/2)), cos(radians(b/2)); return '[%.3ff,%.3ff,%.3ff,%.3ff]' % (x*p, x*q*-1, w_*q, w_*p)
    DIR = ((40, .22), (150, .16), (215, .25), (320, .18)); L = ['scoreboard players add @s ms_ct 1']
    L += [f'execute if score @s ms_ct matches 2 if entity @s[tag=ms_v{i}] run data merge entity @s {{start_interpolation:0,interpolation_duration:24,transformation:{{left_rotation:{lie(*a)}}}}}' for i, a in enumerate(((82, 12), (-74, 25), (15, 86), (95, -30)))]
    L += [f'execute if score @s ms_ct matches 1..60 if entity @s[tag=ms_v{i}] rotated ~{d} 0 positioned ^ ^ ^{v} if block ~ ~ ~ #nu:pass run tp @s ~ ~ ~' for i, (d, v) in enumerate(DIR)]
    L += ['execute if score @s ms_ct matches 1..50 at @s run particle minecraft:large_smoke ~ ~ ~ 0.3 0.3 0.3 0.01 1 force', 'execute if dimension ms:space if score @s ms_ct matches 60.. run return run tag @s remove ms_fall',
          'execute at @s unless loaded ~ ~ ~ run return 0', 'execute at @s if entity @s[y=-200,dy=130] run return run kill @s', 'execute if dimension ms:space run return 0', 'scoreboard players set #q ms_ct 0']
    L += [f'execute if entity @s[tag=ms_r{r}] at @s unless block ~ ~-{r} ~ #nu:pass run scoreboard players set #q ms_ct 1' for r in (1, 2, 3, 4)]
    L += ['execute if score #q ms_ct matches 1 at @s run return run function ms:debris/land', 'execute if score @s ms_ct matches ..6 at @s run return run tp @s ~ ~-0.25 ~', 'execute if score @s ms_ct matches ..14 at @s run return run tp @s ~ ~-0.6 ~', 'execute at @s run tp @s ~ ~-0.95 ~']
    F('fall', '\n'.join(L))
    F('kick', '''execute positioned ^ ^0.4 ^1.6 if block ~ ~ ~ #nu:pass run tp @s ~ ~ ~
tag @s add ms_fall
scoreboard players set @s ms_ct 61
particle minecraft:dust_plume ~ ~ ~ 0.5 0.2 0.5 0.05 4 force''')      # 충돌: 기체 발이나 탄에 차여 밀려난 뒤 다시 떨어진다 (실행 방향 = 미는 방향)
    F('land', '''tag @s remove ms_fall
playsound nu:land player @a ~ ~ ~ 1 0.6
particle minecraft:dust_plume ~ ~-1 ~ 1 0.2 1 0.1 30 force
particle minecraft:campfire_cosy_smoke ~ ~ ~ 0.6 0.3 0.6 0.02 8 force''')
# ---------- 그을음과 금 (ms_export.py) ----------
def texture():      # 256px 네 칸: 그을음 2, 금 2. (밝기, 투명도)
    rng = np.random.default_rng(7); o = np.zeros((256, 256, 2)); g = (np.mgrid[0:128, 0:128]+.5)/64-1
    for k in range(2):
        r = np.hypot(*g); a = np.arctan2(*g); wob = sum(rng.uniform(.5, 1)*.22/n*np.sin(n*a+rng.uniform(0, 6)) for n in (1, 2, 3, 5, 8)); n = np.kron(rng.random((32, 32)), np.ones((4, 4))); al = np.clip((.86+wob-r)/.7, 0, 1)**.8*(.72+.4*n); o[:128, k*128:(k+1)*128] = np.dstack([14+22*n, np.clip(al, 0, .93)*255])
        c = np.zeros((128, 128)); 
        def walk(x, y, d, l, w):
            while l > 0 and 3 < x < 124 and 3 < y < 124:
                d += rng.normal(0, .2)+(rng.random() < .12)*rng.choice((-.7, .7)); x += np.cos(d)*2; y += np.sin(d)*2; l -= 2; q = max(1, int(round(w))); c[int(y):int(y)+q, int(x):int(x)+q] = 1; w = max(1, w-.06)
                if rng.random() < .1 and l > 14: walk(x, y, d+rng.choice((-1, 1))*rng.uniform(.6, 1.2), l*.6, w*.6)
        for j in range(5): walk(64+rng.uniform(-5, 5), 64+rng.uniform(-5, 5), j*1.257+rng.uniform(-.4, .4), 96, 3.6)
        yy, xx = np.mgrid[0:128, 0:128]; hole = np.hypot(xx-64, yy-64) < 4+2*np.sin(3*np.arctan2(yy-64, xx-64)+k); c[hole] = 1; ed = np.roll(np.roll(c, 1, 0), 1, 1) > c; o[128:, k*128:(k+1)*128] = np.dstack([np.where(c > 0, 10, 150.), np.where(c > 0, 255, np.where(ed, 120, 0))])
    return o
def decals(prims, faces_of, axes, seed):      # 부위에서 넓은 면을 골라 그 안에 들어가는 사각형을 놓는다 -> [(중심, 회전, 크기, 칸)]
    F = []; rng = np.random.default_rng(seed)
    for col, fs, vis, off in faces_of(prims):
        if col[0].isupper() and len(col) == 1: continue
        for n, v in vis:
            u, w = axes(n, v); c = v.mean(0); q = np.stack([(v-c)@u, (v-c)@w], 1); hx, hy = np.abs(q).max(0)
            m = np.roll(q, -1, 0)-q; ok = lambda s: all((e[0]*(y-p[1])-e[1]*(x-p[0]))*sg >= -1e-6 for p, e in zip(q, m) for x in (-hx*s, hx*s) for y in (-hy*s, hy*s)); sg = np.sign(sum(q[i][0]*q[(i+1) % len(q)][1]-q[(i+1) % len(q)][0]*q[i][1] for i in range(len(q))))
            s = next((s for s in np.arange(1, .28, -.06) if ok(s)), 0)
            if s and min(hx, hy)*s > .16 and n[1] > -.7: F.append((hx*hy*s*s*(1.25 if n[2] > .3 else 1), n, c, u, w, hx*s, hy*s, off))
    F.sort(key=lambda t: -t[0]); out = []; used = []
    for a, n, c, u, w, hx, hy, off in F:
        if any(n@m > .9 and np.linalg.norm(c-d) < 1.2 for m, d in used) or len(used) == 5: continue
        i = len(used); used.append((n, c)); R = np.stack([u, w, n], 1); k = int(rng.integers(0, 2)); P = c
        if i in (0, 1, 3): out.append((P+n*(off+.02), R, np.array([2*hx, 2*hy, 0]), k))
        if i in (0, 2, 4): z = min(hx, hy, 1.5); g = min(max(hx, hy), z*1.5); out.append((P+n*(off+.035), R, np.array([2*(g if hx >= hy else z), 2*(z if hx >= hy else g), 0]), 2+k))
    return out
