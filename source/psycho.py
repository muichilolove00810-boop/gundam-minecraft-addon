# 사이코 필드 (유니콘, 밴시의 디스트로이 모드): 방어막, 두 기체 공명, 각성. 자료집의 기능 기획서를 20m 기체 크기에 맞춘 것
#   핫바 7번 아이템 우클릭: 켜기/끄기. '각성 준비'가 뜨면 우클릭 = 각성. 감응과 에너지는 1점 = 20 으로 센다 (틱마다 1 = 초당 1점)
#   점수: ps 감응, pe 에너지, pf 방어막 내구(x10, 0 = 꺼짐), pt 남은 틱, pc 냉각, pr 공명, px 각성까지 쌓인 양, pw 각성 남은 틱
#   방어막에 닿은 탄은 등급에 상관없이 ms:field/hit 가 지운다 (안에서 쏜 탄은 그대로 나간다). 탄이 아닌 공격은 체력 대신 방어막이 깎인다 (hp/tick)
import re
R1, R2, HP1, HP2 = 16, 30, 2400, 16000      # 반지름(블록), 내구: 보통, 공명·각성
T1, T2, TW, COOL, LINK = 240, 160, 300, 900, 48; OBJ = 'ps pe pf pt pc pr px pw'.split(); MR = 1.0      # MR: 방어막 모델의 반지름(블록)
GREEN = (0x34, 0xF5, 0xA6)
def recolor(c, fr):      # 각성: 빛나는 사이코 프레임(색 fr)만 초록으로
    return GREEN[0] << 16 | GREEN[1] << 8 | GREEN[2] | 0x070707 if c == int(fr, 16) | 0x070707 else c
def shots(name, s):      # 모든 엔진의 탄: 방어막 확인
    if name == 'load': return s+'\nscoreboard objectives add ms_key dummy\nscoreboard objectives add ms_fh dummy'
    if name == 'shot/step': return 'execute if score #fld ms_key matches 1.. store result score #fb nu_tmp run function ms:field/hit\nexecute if score #fld ms_key matches 1.. if score #fb nu_tmp matches 1 run return 0\n'+s
    return s
def lines(name, s):      # 디스트로이 모드가 있는 등급만
    if name == 'load': return s+''.join(f'\nscoreboard objectives add nu_{o} dummy' for o in OBJ)
    if name == 'spawn_init': return s+''.join(f'\nscoreboard players set @s nu_{o} 0' for o in OBJ)
    if name == 'mech/tick': return s.replace('\ntag @a remove nu_me', '\nexecute if entity @s[tag=nu_ntd] run function nu:psycho/tick\nexecute if entity @s[tag=!nu_ntd] if score @s nu_pf matches 1.. run function nu:psycho/off\ntag @a remove nu_me')
    if name == 'tick': return s+'\nexecute as @e[type=item_display,tag=nu_fld] run function nu:psycho/watch'
    if name == 'hp/tick': a = 'execute if score #dl nu_tmp matches 11.. run return run function nu:hp/hurt'; assert a in s; return s.replace(a, 'execute if score #dl nu_tmp matches 11.. if entity @s[tag=nu_ntd] run function nu:psycho/soak\n'+a)
    if name == 'form/timer': return 'execute if score @s nu_pw matches 1.. run return 0\n'+s      # 각성하는 동안에는 5분 시계가 멈춘다
    if name == 'mech/hud': a = 'scoreboard players set @s nu_hud 0'; return s.replace(a, a+'\nscoreboard players set #20 nu_tmp 20\nscoreboard players set #10 nu_tmp 10\n'+'\n'.join(f'scoreboard players operation #{k} nu_tmp = @s nu_{k}\nscoreboard players operation #{k} nu_tmp /= #{d} nu_tmp' for k, d in (('ps', 20), ('pe', 20), ('pc', 20), ('pw', 20), ('pf', 10))), 1)
    return s
def hud():
    n = lambda k, c='white': '{"score":{"name":"#%s","objective":"nu_tmp"},"color":"%s"}' % (k, c); t = lambda x, c='gray': '{"text":"%s","color":"%s"}' % (x, c)
    a = lambda cond, L: f'execute if score @s nu_wpn matches 10 {cond} run title @a[tag=nu_me] actionbar ['+','.join(L)+']'; G = '#34F5A6'
    st = [t('  감응 '), n('ps', G), t('  에너지 '), n('pe', 'aqua')]
    return [a('if score @s nu_pw matches 1..', [t('AWAKENING : ACTIVE ', G), n('pw', G), t('초', G), t('   BARRIER '), n('pf')]),
        a('if score @s nu_pw matches 0 if score @s nu_px matches 160.. if score @s nu_pf matches 1..', [t('OVERLIMIT SYNC : READY  ■ 우클릭: 각성', G), t('   BARRIER '), n('pf')]),
        a('if score @s nu_pw matches 0 unless score @s nu_px matches 160.. if score @s nu_pr matches 1 if score @s nu_pf matches 1..', [t('RESONANCE LINK : ESTABLISHED', G), t('   BARRIER '), n('pf')]+st),
        a('if score @s nu_pw matches 0 unless score @s nu_px matches 160.. if score @s nu_pr matches 0 if score @s nu_pf matches 1..', [t('PSYCHO-FIELD : ACTIVE', '#FF6E8A'), t('   BARRIER '), n('pf')]+st),
        a('if score @s nu_pf matches 0 if score @s nu_pc matches 1..', [t('SYSTEM COOLING : '), n('pc'), t('초')]+st),
        a('if score @s nu_pf matches 0 if score @s nu_pc matches 0', [t('PSYCHO-FIELD : STANDBY  ■ 우클릭', '#FF6E8A')]+st)]
def sphere(tag, R, dur): return '{Tags:[nu,nu_fld,nu_fnew,ms_fld,%s],teleport_duration:2,brightness:{sky:15,block:15},view_range:4f,item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"ms:field","minecraft:custom_model_data":{colors:[%d]}}},transformation:{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[%sf,%sf,%sf],right_rotation:[0f,0f,0f,1f]}}' % (tag, 0x34F5A6 if R == R2 else 0xFF6E8A, *['%.2f' % (R/MR)]*3)
def install(g):
    fn, K, SEAT, snd, CD = (g[k] for k in ('fn', 'K', 'SEAT', 'snd', 'CD')); C = f'~ ~{10.5*K-SEAT:.2f} ~'; ME = '@a[tag=nu_me]'; mine = lambda c: f'execute as @e[type=item_display,tag=nu_fld] if score @s nu_id = #id nu_id {c}'
    say = lambda a, b, c: f'title {ME} times 3 30 8\ntitle {ME} subtitle {{"text":"{b}","color":"gray"}}\ntitle {ME} title {{"text":"{a}","color":"{c}"}}'; no = lambda c, x: f'execute {c} run return run title {ME} actionbar {{"text":"{x}","color":"red"}}'
    fn('psycho/use', f'''execute if score @s nu_pw matches 1.. run return 0
execute if score @s nu_pf matches 1.. if score @s nu_px matches 160.. run return run function nu:psycho/awake {CD}
execute if score @s nu_pf matches 1.. run return run function nu:psycho/off
{no('if score @s nu_pc matches 1..', '냉각 중입니다')}
{no('unless score @s nu_ps matches 800..', '감응이 40 이상이어야 합니다')}
{no('unless score @s nu_pe matches 400..', '에너지가 20 이상이어야 합니다')}
scoreboard players set @s nu_pf {HP1}
scoreboard players set @s nu_pt {T1}
scoreboard players set @s nu_pr 0
scoreboard players set @s nu_px 0
execute positioned {C} run summon item_display ~ ~ ~ {sphere('ms_fld_s', R1, 8)}
function nu:psycho/own
{snd('barrier', 1.6, .8)}
{say('PSYCHO-FIELD', '방어막 전개', '#FF6E8A')}''')
    fn('psycho/own', '''scoreboard players operation @e[type=item_display,tag=nu_fnew] nu_id = @s nu_id
scoreboard players set @e[type=item_display,tag=nu_fnew] ms_fh 0
tag @e[type=item_display,tag=nu_fnew] remove nu_fnew''')
    big = lambda: f'''scoreboard players operation #id nu_id = @s nu_id
{mine('run kill @s')}
execute positioned {C} run summon item_display ~ ~ ~ {sphere('ms_fld_l', R2, 14)}
function nu:psycho/own
scoreboard players set @s nu_pf {HP2}'''
    fn('psycho/tick', f'''execute if score @s nu_pc matches 1.. run scoreboard players remove @s nu_pc 1
execute if score @s nu_ps matches 0 run scoreboard players set @s nu_pe 2000
execute if score @s nu_ps matches 0 run scoreboard players set @s nu_ps 600
execute if score #p nu_tmp matches 1 if score @s nu_ps matches ..1999 run scoreboard players add @s nu_ps 1
execute if score @s nu_pf matches 0 if score @s nu_pe matches ..1998 run scoreboard players add @s nu_pe 2
execute if score @s nu_pf matches 1.. run function nu:psycho/field''')
    fn('psycho/field', f'''scoreboard players operation #id nu_id = @s nu_id
execute if score #p nu_tmp matches 0 run return run function nu:psycho/off
execute if score @s nu_pw matches 0 run scoreboard players remove @s nu_pe 4
execute if score @s nu_pw matches 0 if score @s nu_ps matches ..1998 run scoreboard players add @s nu_ps 2
scoreboard players remove @s nu_pt 1
execute if score @s nu_pw matches 1.. run function nu:psycho/aura
execute if score @s nu_pt matches ..0 run return run function nu:psycho/off
execute if score @s nu_pe matches ..0 run return run function nu:psycho/off
scoreboard players set #fh nu_tmp 0
execute positioned {C} as @e[type=item_display,tag=nu_fld,distance=..60] if score @s nu_id = #id nu_id run function nu:psycho/ball
execute if score #fh nu_tmp matches 1.. run function nu:psycho/took
execute if score @s nu_pf matches ..0 run return run function nu:psycho/broken
execute if score @s nu_pr matches 0 if score @s nu_ps matches 1600.. run function nu:psycho/seek
execute if score @s nu_pr matches 1 if score @s nu_px matches ..159 run scoreboard players add @s nu_px 3
execute if score @s nu_pr matches 0 if score @s nu_ps matches 1900.. if score @s nu_px matches ..159 run scoreboard players add @s nu_px 1
execute if score @s nu_px matches 160.. if score @s nu_pw matches 0 if score @s nu_pt matches ..60 run scoreboard players set @s nu_pt 60
execute if score @s nu_px matches 160..999 run function nu:psycho/ready''')      # 준비된 뒤에는 고를 시간을 준다 (에너지가 떨어지면 끝난다)
    fn('psycho/ready', f'scoreboard players set @s nu_px 1000\nexecute if score @s nu_pe matches ..799 run scoreboard players set @s nu_pe 800\n{say("OVERLIMIT SYNC", "7번 칸 우클릭: 각성", "#34F5A6")}\n'+snd('ui', 1, .7, who=ME))
    fn('psycho/ball', f'''tp @s ~ ~ ~
scoreboard players operation #fh nu_tmp += @s ms_fh
scoreboard players set @s ms_fh 0
execute if entity @s[tag=ms_fld_s] as @e[type=#nu:shots,distance=..{R1}] at @s run function ms:field/shot
execute if entity @s[tag=ms_fld_l] as @e[type=#nu:shots,distance=..{R2}] at @s run function ms:field/shot
execute if entity @s[tag=ms_fld_s] run effect give @a[distance=..{R1}] minecraft:resistance 1 3 true
execute if entity @s[tag=ms_fld_l] run effect give @a[distance=..{R2}] minecraft:resistance 1 3 true''')
    fn('psycho/took', '''scoreboard players set #10 nu_tmp 10
execute if score @s nu_px matches ..159 run scoreboard players operation @s nu_px += #fh nu_tmp
execute if score @s nu_px matches 160..999 run scoreboard players set @s nu_px 160
scoreboard players operation @s nu_ps += #fh nu_tmp
execute if score @s nu_ps matches 2001.. run scoreboard players set @s nu_ps 2000
scoreboard players operation #fh nu_tmp *= #10 nu_tmp
scoreboard players operation @s nu_pf -= #fh nu_tmp''')      # 막을수록 감응이 오른다
    fn('psycho/soak', '''scoreboard players set #10 nu_tmp 10
scoreboard players operation #q nu_tmp = #dl nu_tmp
scoreboard players operation #q nu_tmp /= #10 nu_tmp
scoreboard players operation @s nu_ps += #q nu_tmp
execute if score @s nu_ps matches 2001.. run scoreboard players set @s nu_ps 2000
execute unless score @s nu_pf matches 1.. run return 0
scoreboard players operation @s nu_pf -= #dl nu_tmp
scoreboard players set #dl nu_tmp 0
execute if score @s nu_pf matches 1.. run return 0
scoreboard players operation #dl nu_tmp -= @s nu_pf
function nu:psycho/broken''')      # 남은 피해만 기체로 넘어간다
    fn('psycho/seek', f'''scoreboard players set #rs nu_tmp 0
tag @s add nu_psme
execute as @e[type=item_display,tag=nu_ntd,tag=nu_root,tag=!nu_psme,distance=..{LINK}] if score @s nu_pf matches 1.. if score @s nu_ps matches 1600.. run scoreboard players set #rs nu_tmp 1
execute if score #rs nu_tmp matches 1 as @e[type=item_display,tag=nu_ntd,tag=nu_root,tag=!nu_psme,distance=..{LINK}] if score @s nu_pf matches 1.. if score @s nu_ps matches 1600.. if score @s nu_pr matches 0 at @s run function nu:psycho/link
tag @s remove nu_psme
execute if score #rs nu_tmp matches 1 run function nu:psycho/link''')
    fn('psycho/link', f'''scoreboard players set @s nu_pr 1
scoreboard players set @s nu_pt {T2}
execute if score @s nu_pe matches ..799 run scoreboard players set @s nu_pe 800
{big()}
tag @a remove nu_psp
execute on passengers if entity @s[type=player] run tag @s add nu_psp
'''+say('RESONANCE LINK', '두 기체의 방어막이 이어졌습니다', '#34F5A6').replace(ME, '@a[tag=nu_psp]')+f'''
tag @a remove nu_psp
{snd('barrier', 2, .6)}''')
    fn('psycho/awake', f'''scoreboard players set @s nu_pw {TW}
scoreboard players set @s nu_pt {TW}
scoreboard players set @s nu_px 0
scoreboard players set @s nu_ps 2000
{big()}
$function nu:m/$(m)/aw
{snd('barrier', 2, .5)}
{snd('boot', 1.4, .7)}
execute positioned {C} run particle minecraft:flash{{color:[0.2,0.96,0.65,1.0]}} ~ ~ ~ 0 0 0 0 1 force
{say('AWAKENING', '사이코 프레임 공명', '#34F5A6')}''')
    fn('psycho/aura', f'''scoreboard players remove @s nu_pw 1
scoreboard players operation #q nu_tmp = @s nu_hx
scoreboard players set #r nu_tmp 600
scoreboard players operation #q nu_tmp /= #r nu_tmp
scoreboard players operation @s nu_hp += #q nu_tmp
execute if score @s nu_hp > @s nu_hx run scoreboard players operation @s nu_hp = @s nu_hx
execute positioned {C} run particle minecraft:dust_color_transition{{from_color:[0.2,0.96,0.65],to_color:[0.75,1.0,0.95],scale:2.4}} ~ ~ ~ {3*K:.1f} {6*K:.1f} {3*K:.1f} 0 5 force
execute positioned {C} run particle minecraft:end_rod ~ ~ ~ {3*K:.1f} {6*K:.1f} {3*K:.1f} 0.03 1 force
execute if score @s nu_pw matches 0 run scoreboard players set @s nu_pt 0''')
    fn('psycho/broken', f'''{snd('barrier', 1.6, 1.6)}
execute positioned {C} run particle minecraft:electric_spark ~ ~ ~ 7 7 7 0.6 80 force
function nu:psycho/off''')
    fn('psycho/off', f'''scoreboard players operation #id nu_id = @s nu_id
{mine('run kill @s')}
execute if entity @s[tag=nu_aw] run function nu:psycho/calm {CD}
scoreboard players set @s nu_pc {COOL}
execute if score @s nu_pr matches 0 if entity @s[tag=!nu_aw] run scoreboard players set @s nu_pc 200
tag @s remove nu_aw
scoreboard players set @s nu_pf 0
scoreboard players set @s nu_pr 0
scoreboard players set @s nu_px 0
scoreboard players set @s nu_pw 0
{snd('undock', 1, .8)}''')      # 보통 방어막은 10초, 공명과 각성 뒤에는 45초 냉각
    fn('psycho/calm', '''scoreboard players set @s nu_ps 400
execute if score #p nu_tmp matches 1 run return run function nu:mech/mark '''+CD+'''
execute on passengers if entity @s[tag=nu_part] run data remove entity @s item.components."minecraft:custom_model_data"''')
    fn('psycho/watch', f'''scoreboard players operation #id nu_id = @s nu_id
scoreboard players set #fw nu_tmp 0
execute as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id if score @s nu_pf matches 1.. run scoreboard players set #fw nu_tmp 1
execute if score #fw nu_tmp matches 0 run kill @s''')
def awake_marks(colors, order, fr):      # colors: {부품: [표식이 붙기 전 색]}, order: 색에 표식을 붙이는 함수
    return 'tag @s add nu_aw\n'+'\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {brightness:{sky:15,block:15},item:{components:{"minecraft:custom_model_data":{colors:[%s]}}}}' % (p, ','.join(str(order(p, recolor(c, fr))) for c in L)) for p, L in colors.items())
TICK = ['execute store result score #fld ms_key if entity @e[type=item_display,tag=ms_fld]']
def build(w):      # 등급에 상관없는 함수 (ms_list.py)
    spark = 'particle minecraft:dust_color_transition{from_color:[1.0,1.0,1.0],to_color:[0.3,0.95,0.75],scale:3} ~ ~ ~ 1 1 1 0 25 force\nparticle minecraft:electric_spark ~ ~ ~ 0.8 0.8 0.8 0.8 14 force\nplaysound nu:barrier player @a ~ ~ ~ 0.8 1.2\n'
    near = lambda n, v: f'execute if entity @e[type=item_display,tag=ms_fld_s,distance=..{R1}] run scoreboard players set #{n} ms_key {v}\nexecute if entity @e[type=item_display,tag=ms_fld_l,distance=..{R2}] run scoreboard players set #{n} ms_key {v}\n'
    w('ms/function/field/hit.mcfunction', 'execute if entity @s[tag=ms_free] run return 0\nscoreboard players set #in ms_key 0\n'+near('in', 1)+'''execute if entity @s[tag=!ms_seen] run return run function ms:field/first
execute if score #in ms_key matches 0 run return 0
scoreboard players set #fd ms_key 60
execute if data entity @s item.components."minecraft:custom_data".d store result score #fd ms_key run data get entity @s item.components."minecraft:custom_data".d
scoreboard players operation @e[type=item_display,tag=ms_fld,distance=..'''+str(R2)+''',sort=nearest,limit=1] ms_fh += #fd ms_key
'''+spark+'kill @s\nreturn 1\n')
    w('ms/function/field/first.mcfunction', 'tag @s add ms_seen\nexecute if score #in ms_key matches 1 run tag @s add ms_free\nreturn 0\n')
    w('ms/function/field/shot.mcfunction', 'execute if data entity @s {inGround:1b} run return 0\nscoreboard players add @e[type=item_display,tag=ms_fld,distance=..'+str(R2)+',sort=nearest,limit=1] ms_fh 5\n'+spark+'kill @s\n')
def model():      # 방어막 모델: 이십면체를 한 번 나눈 80면. 면마다 안팎 두 겹의 삼각형 텍스처. (중심, 회전행렬, 크기) 목록을 돌려준다
    import numpy as np
    t = (1+5**.5)/2; V = [np.array(v, float)/np.hypot(1, t) for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; u = lambda v: v/np.linalg.norm(v); out = []
    for a, b, c in F:
        a, b, c = V[a], V[b], V[c]; ab, bc, ca = u(a+b), u(b+c), u(c+a)
        for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
            i = min(range(3), key=lambda i: abs(np.linalg.norm(q[i]-q[i-1])-np.linalg.norm(q[i]-q[(i+1) % 3]))); top, p, r = q[i], q[(i+1) % 3], q[(i+2) % 3]      # 꼭대기 = 이등변의 꼭짓점
            x = u(r-p); m = (p+r)/2; y = u((top-m)-x*((top-m)@x)); n = np.cross(x, y)
            if n@m < 0: x = -x; n = -n
            out.append(((m+(top-m)/2), np.stack([x, y, n], 1), (np.linalg.norm(r-p), np.linalg.norm(top-m))))
    return out
