# 변신·분리 연출: 기체 정면에 카메라를 두고 파일럿 시점을 잠시 옮긴다 (ms_engine.py)
# 관전 모드로 카메라 엔티티(nu_cam)를 보게 했다가, 끝나면 원래 게임 모드로 되돌리고 다시 태운다. 점수: 기체 nu_ct 남은 시간, 플레이어 nu_gm 원래 게임 모드
# 끄기: /function ms:cine_off   켜기: /function ms:cine_on
def install(g):
    fn, K, SEAT, w = g['fn'], g['K'], g['SEAT'], g['w']; mine = lambda sel: f'execute as {sel} if score @s nu_id = #id nu_id'
    H, D = -SEAT+10.5*K, round(26*K)      # 카메라 높이(조종석 기준)와 거리
    fn('cine/start', f'''execute if score #nocine ms_key matches 1 run return 0
execute unless entity @a[tag=nu_me] run return 0
execute if score @s nu_ct matches 1.. run return 0
scoreboard players operation @s nu_ct = #ct nu_tmp
scoreboard players operation #id nu_id = @s nu_id
scoreboard players set #n nu_tmp {D}
execute rotated ~ 0 positioned ^ ^{H:.2f} ^4 run function nu:cine/ray
scoreboard players operation @e[type=item_display,tag=nu_cnew] nu_id = @s nu_id
execute as @a[tag=nu_me,limit=1] run function nu:cine/look
tag @e[type=item_display,tag=nu_cnew] remove nu_cnew''')
    fn('cine/ray', '''scoreboard players remove #n nu_tmp 1
execute if score #n nu_tmp matches 4.. if block ~ ~ ~ #nu:pass if block ^ ^ ^1.5 #nu:pass positioned ^ ^ ^1 run return run function nu:cine/ray
summon item_display ~ ~ ~ {Tags:[nu,nu_cam,nu_cnew],teleport_duration:3}
execute rotated ~180 -5 run tp @e[type=item_display,tag=nu_cnew] ~ ~ ~ ~ ~''')      # 정면으로 나아가다 벽을 만나면 그 앞에서 본다
    fn('cine/look', '''tag @s add nu_cine
scoreboard players set @s nu_gm 0
execute if entity @s[gamemode=creative] run scoreboard players set @s nu_gm 1
execute if entity @s[gamemode=adventure] run scoreboard players set @s nu_gm 2
execute if items entity @s weapon.offhand *[custom_data~{nu_w:1b}] run item modify entity @s weapon.offhand {type:"minecraft:set_components",components:{"!minecraft:equippable":{}}}
title @s actionbar ""
gamemode spectator @s
spectate @e[type=item_display,tag=nu_cnew,limit=1] @s''')
    fn('cine/free', '''tag @s remove nu_cine
spectate
execute if score @s nu_gm matches 0 run gamemode survival @s
execute if score @s nu_gm matches 1 run gamemode creative @s
execute if score @s nu_gm matches 2 run gamemode adventure @s''')
    fn('cine/tick', f'''scoreboard players remove @s nu_ct 1
scoreboard players operation #id nu_id = @s nu_id
{mine('@e[type=item_display,tag=nu_cam]')} at @s run tp @s ^0.05 ^0.02 ^0.06
execute if score @s nu_ct matches ..0 run function nu:cine/end''')
    fn('cine/end', f'''tag @e[type=item_display,tag=nu_ckr] remove nu_ckr
tag @s add nu_ckr
{mine('@a[tag=nu_cine]')} at @e[type=item_display,tag=nu_ckr,limit=1] run function nu:cine/back
tag @s remove nu_ckr
scoreboard players set @s nu_us -1
{mine('@e[type=item_display,tag=nu_cam]')} run kill @s''')
    fn('cine/back', '''function nu:cine/free
tp @s ~ ~ ~ ~ 0
ride @s mount @e[type=item_display,tag=nu_ckr,limit=1]
scoreboard players set @s nu_lm 22
execute on vehicle if entity @s[tag=nu_fm] run function nu:mech/refit '''+g['CD']+'''
execute on vehicle run function nu:pilot/screen_all''')
    fn('mech/refit', 'function nu:mech/mark '+g['CD']+'\n$execute on passengers if entity @s[type=player] run function nu:m/$(m)/rekit') if g['MATE'] else fn('mech/refit', '')      # 연출 중에 바뀐 무장을 다시 받는다
    fn('pilot/screen_all', 'tag @a remove nu_me\nexecute on passengers if entity @s[type=player] run tag @s add nu_me\nfunction nu:pilot/screen')
    # 연출 중에 나갔다 들어왔거나 기체가 사라진 경우
    fn('cine/watch', f'''scoreboard players operation #id nu_id = @s nu_id
scoreboard players set #cw nu_tmp 0
{mine('@e[type=item_display,tag=nu_root]')} if score @s nu_ct matches 1.. run scoreboard players set #cw nu_tmp 1
execute if score #cw nu_tmp matches 1 run return 0
{mine('@e[type=item_display,tag=nu_root]')} at @s run function nu:cine/end
execute if entity @s[tag=nu_cine] run function nu:cine/free''')
    w('ms/function/cine_off.mcfunction', 'scoreboard players set #nocine ms_key 1\ntellraw @s {"text":"변신 연출: 꺼짐","color":"gray"}\n'); w('ms/function/cine_on.mcfunction', 'scoreboard players set #nocine ms_key 0\ntellraw @s {"text":"변신 연출: 켜짐","color":"green"}\n')
def lines(name, s):
    if name == 'tick': return s.replace('execute as @a[tag=nu_pilot] run function nu:pilot/check', 'execute as @a[tag=nu_cine] run function nu:cine/watch\nexecute as @a[tag=nu_pilot,tag=!nu_cine] run function nu:pilot/check', 1)
    if name == 'pilot/leave': return 'execute if entity @s[tag=nu_cine] run function nu:cine/free\n'+s
    if name in ('mech/move', 'mech/vertical'): return 'execute if score @s nu_ct matches 1.. run return 0\n'+s      # 조종사가 없는 동안 제자리에 떠 있는다
    if name == 'hp/tick':      # 관전 모드에서는 투명한 몸통이 비쳐 보인다: 연출 동안 하늘 높이 치워 둔다 (그동안 피해도 받지 않는다)
        L = s.splitlines(); i = next(i for i, l in enumerate(L) if l.endswith('run function nu:hp/body')); q = L[i].split(' as ', 1)
        return '\n'.join(L[:i]+['execute if score @s nu_ct matches 1.. positioned ~ ~360 ~ as '+q[1], 'execute if score @s nu_ct matches 1.. run return 0']+L[i:])
    if name == 'mech/tick': return s+'\nexecute if score @s nu_ct matches 1.. at @s run function nu:cine/tick'
    if name == 'mech/remove': return s.replace('\nkill @s', '\nexecute as @e[type=item_display,tag=nu_cam] if score @s nu_id = #id nu_id run kill @s\nkill @s', 1) if s.count('\nkill @s') == 1 else s
    return s
START = lambda n: f'\nscoreboard players set #ct nu_tmp {n}\nfunction nu:cine/start'
