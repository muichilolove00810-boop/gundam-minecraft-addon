# 분리된 유닛을 따로 조종하기 (ms_engine.py)
# 분리 형태에서 첫 조종 입력이 들어오면, 떨어져 있던 부품을 새 루트(nu_dr)에 옮겨 태워 따로 날게 한다. 변신 아이템을 쓰거나 내리면 다시 붙는다
# 입력: 모드가 보내는 방향키 점수 ms_key (비트 1 앞 2 뒤 4 왼쪽 8 오른쪽 16 위 32 아래 64 발사), 또는 전용 아이템을 들고 WASD, 스페이스, Ctrl, 우클릭
import numpy as np, transform as TR
LOW = ['waist', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR']; ARM = ['hoodL', 'hoodR', 'uarmL', 'uarmR', 'farmL', 'farmR']
GROUP = dict(sp_x=LOW+['hoodL', 'uarmL', 'farmL', 'shield'], sp_i=LOW, sp_l=LOW, sp_a=LOW+ARM, sp_f=LOW+ARM)      # 변신 분리 형태: 떨어져 나가는 부품
FORM = dict(oo_raiser_split=['wingL', 'wingR'], raphael_split=['wingL', 'wingR'], seraphim=None)      # 모습이 바뀌는 분리. None = 원래 기체 전체가 따로 난다
NAME = dict(sp_x='하체와 왼팔', sp_i='레그 플라이어', sp_l='하체 유닛', sp_a='G 웨어', sp_f='G 웨어', oo_raiser_split='오라이저', raphael_split='세라비 II', seraphim='세라비')
SPD = 1.15; LEASH = 90
def key(u): t = TR.TF.get(u['id']); return u['id'] if u['id'] in FORM else t if t in GROUP else None
def tags(u): k = key(u); return ['nu_dcan', 'nu_dk_'+k]+['nu_dsh']*(u['id'] in FORM and FORM[u['id']] is None) if k else []
KS = ('kf', 'kb', 'kl', 'kr', 'ku', 'kd', 'kx')
def install(g):
    fn, M, K, SEAT, UN, trans, full, CUR, snd = (g[k] for k in ('fn', 'M', 'K', 'SEAT', 'UN', 'trans', 'full', 'CUR', 'snd')); US = [u for u in UN if key(u)]
    if not US: return False
    P = '@a[tag=nu_me,limit=1]'; mine = lambda c: f'execute as @e[type=item_display,tag=nu_dr] if score @s nu_id = #id nu_id {c}'
    fn('drone/input', '\n'.join(f'scoreboard players set @s nu_{k} 0' for k in KS)+'\nscoreboard players set #dk nu_tmp 0\nexecute unless entity @a[tag=nu_me] run return 0\nscoreboard players add @a[tag=nu_me] ms_key 0\nscoreboard players operation #dk nu_tmp = '+P+' ms_key\n'
       + '\n'.join(f'execute if score #dk nu_tmp matches {1 << i}.. run scoreboard players set @s nu_{k} 1\nexecute if score #dk nu_tmp matches {1 << i}.. run scoreboard players remove #dk nu_tmp {1 << i}' for i, k in reversed(list(enumerate(KS))))
       + '\nexecute if items entity '+P+' weapon.mainhand *[custom_data~{nu:"unit"}] run function nu:drone/take')
    fn('drone/take', '\n'.join(f'execute if score @s nu_{a} matches 1 run scoreboard players set @s nu_{b} 1\nscoreboard players set @s nu_{a} 0' for a, b in zip('fblrjs', KS)))      # 아이템을 들고 있으면 이동 키가 기체 대신 유닛으로 간다
    fn('drone/tick', f'''scoreboard players operation #id nu_id = @s nu_id
scoreboard players set #dn nu_tmp 1
execute if entity @s[tag=nu_tf] unless score @s nu_tf matches 1 run scoreboard players set #dn nu_tmp 0
execute if score @s nu_tt matches 1.. run scoreboard players set #dn nu_tmp 0
execute if score #p nu_tmp matches 0 if entity @s[tag=!nu_dsh] run scoreboard players set #dn nu_tmp 0
execute if score @s nu_kc matches 1.. run scoreboard players remove @s nu_kc 1
execute if score #dn nu_tmp matches 0 if entity @s[tag=nu_dron,tag=!nu_dsh] run return run function nu:drone/dock
execute if score #dn nu_tmp matches 0 run return 0
scoreboard players set #dm nu_tmp 0
'''+'\n'.join(f'execute if score @s nu_{k} matches 1 run scoreboard players set #dm nu_tmp 1' for k in KS)+'''
execute if entity @s[tag=!nu_dron,tag=nu_dsh] run function nu:drone/out
execute if entity @s[tag=!nu_dron] if score #dm nu_tmp matches 1 run function nu:drone/out
execute if entity @s[tag=!nu_dron] run return 0
'''+'\n'.join(f'scoreboard players operation #{k} nu_tmp = @s nu_{k}' for k in KS)+f'''
tag @e[type=item_display,tag=nu_dkr] remove nu_dkr
tag @s add nu_dkr
scoreboard players set #dn nu_tmp 0
{mine('at @s run function nu:drone/move')}
execute if score #dn nu_tmp matches 0 run return run function nu:drone/lost
execute if score #dn nu_tmp matches 2 run return run function nu:drone/dock
execute if score @s nu_kx matches 1 run function nu:drone/shoot {g['CD']}''')
    go = lambda k, a, b: f'execute if score #{k} nu_tmp matches 1 rotated as {P} if block {b} #nu:pass if block {a} #nu:pass run tp @s {a}'
    fn('drone/move', f'''scoreboard players set #dn nu_tmp 1
execute unless entity @e[type=item_display,tag=nu_dkr,distance=..{LEASH+70}] run return run scoreboard players set #dn nu_tmp 2
execute if score #dm nu_tmp matches 1 rotated as {P} positioned ^ ^ ^1 rotated as @s positioned ^ ^ ^3 run rotate @s facing ~ ~ ~
execute at @s on passengers run rotate @s ~ ~
execute unless entity @e[type=item_display,tag=nu_dkr,distance=..{LEASH}] facing entity @e[type=item_display,tag=nu_dkr,limit=1] feet run return run tp @s ^ ^ ^{SPD*1.4:.2f}
{go('kf', f'^ ^ ^{SPD}', '^ ^ ^3.5')}
execute at @s run function nu:drone/side
execute if score #dm nu_tmp matches 1 at @s run function nu:drone/fx''')
    fn('drone/side', '\n'.join('execute at @s '+go(k, a, b)[8:] for k, a, b in (('kb', f'^ ^ ^-{SPD*.6:.2f}', '^ ^ ^-3'), ('kl', f'^{SPD*.7:.2f} ^ ^', '^3 ^ ^'), ('kr', f'^-{SPD*.7:.2f} ^ ^', '^-3 ^ ^'), ('ku', f'~ ~{SPD*.7:.2f} ~', '~ ~3 ~'), ('kd', f'~ ~-{SPD*.7:.2f} ~', '~ ~-3 ~'))))
    fn('drone/fx', '''execute rotated as @s run particle minecraft:small_flame ^ ^ ^-2 0.4 0.3 0.4 0.05 4 force
execute rotated as @s run particle minecraft:smoke ^ ^ ^-2.4 0.4 0.4 0.4 0.04 3 force
scoreboard players add @s nu_jn 1
execute if score @s nu_jn matches 24.. run scoreboard players set @s nu_jn 0
execute if score @s nu_jn matches 1 run playsound nu:jet_loop player @a ~ ~ ~ 0.6 1.2''')
    L = []; T = []
    for u in {key(u): u for u in US}.values():
        k = key(u); sh = u['id'] in FORM and FORM[u['id']] is None; pose = TR.POSES[k]['main'] if k in GROUP else full(); W = TR.world(pose)
        if sh: c = np.array([0, 13.0*K-SEAT+3*K, -13*K]); src = g['MATE'][u['id']][0]; ps = [p for p in M.ORDER if p in src['parts'] and p not in ('jet', 'saber', 'blade', 'rifle')]; off = [0, 13.0*K-SEAT, 0]
        else:
            ps = GROUP.get(k) or FORM[k]; e = u['ext']; q = [((W[p][0]@(np.mean(e[p], 0)+np.array(M.J[p][2]))+W[p][1])*K-[0, SEAT, 0]) for p in ps if p in e]; c = off = np.mean(q, 0)
        def tr(p):      # 새 루트 기준으로 옮긴 변환
            import re; s = trans(p, W); m = re.match(r'\{translation:\[([^\]]*)\]', s); v = np.array([float(x.rstrip('f')) for x in m[1].split(',')])-off; return '{translation:['+','.join('%.4ff' % x for x in v)+']'+s[m.end():]
        if sh:
            d = lambda p: '{id:"minecraft:item_display",Tags:[nu,nu_part,nu_dp],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"ms:%s/%s"}},brightness:{sky:15,block:3},view_range:4f,teleport_duration:2,transformation:%s}' % (src['id'], p.lower(), tr(p))
            body = f'''execute rotated ~ 0 positioned ^{c[0]:.2f} ^{c[1]:.2f} ^{c[2]:.2f} run summon item_display ~ ~ ~ {{Tags:[nu,nu_dr,nu_dnew],teleport_duration:2,Passengers:[{','.join(d(p) for p in ps)}]}}'''
        else:
            body = f'execute rotated ~ 0 positioned ^{c[0]:.2f} ^{c[1]:.2f} ^{c[2]:.2f} run summon item_display ~ ~ ~ {{Tags:[nu,nu_dr,nu_dnew],teleport_duration:2}}\n'+'\n'.join(f'execute on passengers if entity @s[tag=nu_p_{p}] run tag @s add nu_dmv' for p in ps)+'\nexecute as @e[type=item_display,tag=nu_dmv] run function nu:drone/hop\n'+'\n'.join('execute as @e[type=item_display,tag=nu_dmv,tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:0,transformation:%s}' % (p, tr(p)) for p in ps)
        fn(f'drone/{k}', body); L.append(f'execute if entity @s[tag=nu_dk_{k}] run function nu:drone/{k}')
    fn('drone/hop', 'ride @s dismount\nride @s mount @e[type=item_display,tag=nu_dnew,limit=1]\ndata remove entity @s item.components."minecraft:custom_model_data"')
    fn('drone/out', 'tag @s add nu_dron\n'+'\n'.join(L)+'''
scoreboard players operation @e[type=item_display,tag=nu_dnew] nu_id = @s nu_id
execute rotated ~ 0 run rotate @e[type=item_display,tag=nu_dnew,limit=1] ~ 0
execute as @e[type=item_display,tag=nu_dnew] on passengers rotated as @e[type=item_display,tag=nu_dnew,limit=1] run rotate @s ~ 0
tag @e[type=item_display,tag=nu_dmv] remove nu_dmv
tag @e[type=item_display,tag=nu_dnew] remove nu_dnew
'''+snd('undock', 1.4, 1))
    fn('drone/dock', f'''tag @s remove nu_dron
scoreboard players operation #id nu_id = @s nu_id
tag @e[type=item_display,tag=nu_dkr] remove nu_dkr
tag @s add nu_dkr
execute if entity @s[tag=nu_dsh] run {mine('run function nu:drone/kill')}
execute if entity @s[tag=nu_dsh] run return 0
{mine('on passengers run tag @s add nu_dmv')}
execute as @e[type=item_display,tag=nu_dmv] run function nu:drone/join
{mine('run kill @s')}
execute on passengers if entity @s[type=item_display] rotated ~ 0 run rotate @s ~ 0
{snd('dock', 1.4, 1.1)}
execute if entity @a[tag=nu_me] run function nu:mech/mark {g['CD']}
function nu:drone/lost''')
    fn('drone/join', 'ride @s dismount\nride @s mount @e[type=item_display,tag=nu_dkr,limit=1]\ntag @s remove nu_dmv')
    fn('drone/lost', '''tag @s remove nu_dron
execute if score @s nu_tf matches 1.. run return run function nu:tf/rest
scoreboard players set @s nu_ln -1''')
    fn('drone/kill', 'execute on passengers run kill @s\nkill @s')
    fn('drone/shoot', f'''execute if score @s nu_kc matches 1.. run return 0
execute unless entity @s[tag=nu_dron] run return 0
scoreboard players set @s nu_kc 9
{CUR}$data modify storage nu:tmp sc.d set value $(df)
function nu:weapon/aim
{mine('at @s run function nu:drone/muzzle')}''')
    fn('drone/muzzle', f'''execute facing entity @e[type=marker,tag=nu_aim,limit=1] feet positioned ^ ^ ^3.5 {g['fire']('beam')}
execute positioned ^ ^ ^3.5 run function nu:fx/muzzle{g['SC']}
{snd('beam_rifle', .8, 1.2)}''')
    return True
def lines(name, s):
    if name == 'mech/input': return s+'\nexecute if entity @s[tag=nu_dcan] run function nu:drone/input'
    if name == 'mech/tick': return s.replace('\ntag @a remove nu_me', '\nexecute if entity @s[tag=nu_dcan] at @s run function nu:drone/tick\ntag @a remove nu_me') if s.count('\ntag @a remove nu_me') else s
    if name in ('tf/start', 'form/start'): return 'execute if entity @s[tag=nu_dron] run function nu:drone/dock\n'+s
    if name == 'mech/remove': return s.replace('\nexecute on passengers unless entity', '\nexecute as @e[type=item_display,tag=nu_dr] if score @s nu_id = #id nu_id run function nu:drone/kill\nexecute on passengers unless entity', 1)
    return s
