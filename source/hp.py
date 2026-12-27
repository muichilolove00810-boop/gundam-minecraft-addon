# 기체 체력 (ms_engine.py, datapack.py 공용). 점수 nu_hp 현재, nu_hx 최대 (둘 다 10배), nu_hr 마지막 피격 뒤 남은 회복 대기(틱)
# 몸통 판정 = 기체에 겹쳐 둔 보이지 않는 떠돌이 상인(ms_body, 크기 조절). 화살·폭발·몹·다른 기체의 공격을 그대로 맞고, 줄어든 생명력을 매 틱 기체 체력으로 옮긴 뒤 다시 채운다
#   떠돌이 상인을 쓰는 이유: 평화 난이도에서도 남고, 키가 크고 좁고, 좀비·약탈자가 스스로 공격한다. 폭은 좌석 판정(7K)보다 좁아야 탑승 우클릭을 가리지 않는다
import re, trigger, psycho, damage, equip
T = 'minecraft:wandering_trader'; BODY = f'@e[type={T},tag=nu_body]'; WAIT = 300
FOE = f'type={T},tag=ms_body,tag=!nu_ob'      # nu_ob: 지금 공격하는 기체 자신의 몸통
def lines(name, s):      # 거리로 찾는 공격은 발 위치만 보므로, 큰 몸통은 상자가 겹치는지로 따로 찾는다
    out = []
    for l in s.splitlines():
        if 'playsound nu:servo' in l: continue      # 기계음은 쓰지 않는다
        if 'title @a[tag=nu_me] actionbar {' in l: l = re.sub(r'actionbar (\{.*\})$', r'actionbar [\1,{"text":"    내구 ","color":"gray"},{"score":{"name":"#hv","objective":"nu_tmp"},"color":"aqua"},{"text":" / ","color":"gray"},{"score":{"name":"#hm","objective":"nu_tmp"},"color":"gray"}]', l)
        if 'tag=!nu_pilot' not in l: out.append(l); continue
        if 'dx=1' in l: out.append(l.replace('tag=!nu_pilot', 'tag=!nu_pilot,tag=!nu_ob')); continue
        m = re.match(r'(\s*\$?)execute (if|unless) entity @a\[tag=nu_own\] as @e\[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=\.\.([\d.]+)\] run (damage .*)$', l); l = l.replace('tag=!nu_pilot', 'tag=!nu_pilot,tag=!ms_body')
        if name == 'weapon/ray' and 'unless entity' in l: l = l.replace(' if block ~ ~ ~ ', ' if loaded ^ ^ ^1.5 if block ~ ~ ~ ').replace(' positioned ^ ^ ^1.5', f' unless entity @e[{FOE},dx=0,dy=0,dz=0] positioned ^ ^ ^1.5')
        out.append(l)
        if m: r = float(m[3]); out.append(f'{m[1]}execute {m[2]} entity @a[tag=nu_own] positioned ~-{r:g} ~-{r:g} ~-{r:g} as @e[{FOE},dx={2*r-1:g},dy={2*r-1:g},dz={2*r-1:g}] run {m[4]}')
    s = '\n'.join(out)
    if name == 'load': s += '\nteam add ms_body\nteam modify ms_body collisionRule never'
    if name == 'mech/tick': s += '\nexecute at @s run function nu:hp/tick'
    if name == 'mech/remove': s = s.replace('\nexecute on passengers unless entity', f'\nexecute as {BODY} if score @s nu_id = #id nu_id run function nu:hp/gone\nexecute on passengers unless entity', 1); assert 'hp/gone' in s
    if name == 'owner': s += '\nfunction nu:hp/own'
    if name == 'weapon/aim': s = 'scoreboard players operation #cur nu_id = @s nu_id\nfunction nu:hp/own\n'+s
    if name == 'shot/tick': s = s.replace('#cur nu_id = @s nu_id', '#cur nu_id = @s nu_id\nfunction nu:hp/own', 1); assert 'hp/own' in s
    if name == 'pilot/setup': s += '\nattribute @s minecraft:entity_interaction_range modifier remove nu:cockpit\nattribute @s minecraft:entity_interaction_range modifier add nu:cockpit -1 add_multiplied_total'      # 아래를 볼 때 자기 몸통을 누르지 않게
    if name == 'pilot/leave': s = 'attribute @s minecraft:entity_interaction_range modifier remove nu:cockpit\n'+s
    if name == 'mech/hud': s = s.replace('scoreboard players set @s nu_hud 0', 'scoreboard players set @s nu_hud 0\nscoreboard players set #10 nu_tmp 10\nscoreboard players operation #hv nu_tmp = @s nu_hp\nscoreboard players operation #hv nu_tmp /= #10 nu_tmp\nscoreboard players operation #hm nu_tmp = @s nu_hx\nscoreboard players operation #hm nu_tmp /= #10 nu_tmp', 1); assert '#hm' in s
    return equip.lines(name, psycho.shots(name, trigger.lines(name, damage.lines(name, s))))
def install(g, init):      # init: 최대 체력(x10)을 nu_hx 에 넣는 명령
    fn, SEAT = g['fn'], g['SEAT']; K = SEAT/22.3
    fn('hp/own', f'tag @e[type={T},tag=nu_ob] remove nu_ob\nexecute as {BODY} if score @s nu_id = #cur nu_id run tag @s add nu_ob')
    fn('hp/tick', f'''execute if score @s nu_hx matches ..0 run function nu:hp/init
scoreboard players operation #id nu_id = @s nu_id
scoreboard players set #hb nu_tmp 0
scoreboard players set #dl nu_tmp 0
execute positioned ~ ~{-SEAT:.2f} ~ as {BODY} if score @s nu_id = #id nu_id run function nu:hp/body
execute if score #hb nu_tmp matches 0 run function nu:hp/spawn
execute if score #dl nu_tmp matches 11.. run return run function nu:hp/hurt
execute if score @s nu_hr matches 1.. run return run scoreboard players remove @s nu_hr 1
execute if score @s nu_hp >= @s nu_hx run return 0
scoreboard players set #r nu_tmp 2000
scoreboard players operation #q nu_tmp = @s nu_hx
scoreboard players operation #q nu_tmp /= #r nu_tmp
scoreboard players operation @s nu_hp += #q nu_tmp
execute if score @s nu_hp > @s nu_hx run scoreboard players operation @s nu_hp = @s nu_hx''')      # 1 이하의 피해(벽에 낀 질식)는 무시. 15초 동안 안 맞으면 1초에 1% 씩 회복
    fn('hp/init', init+'\nscoreboard players operation @s nu_hp = @s nu_hx')
    fn('hp/body', '''scoreboard players set #hb nu_tmp 1
tp @s ~ ~ ~
execute store result score #g nu_tmp run data get entity @s Health 10
execute if score #g nu_tmp matches 10240.. run return 0
scoreboard players set #dl nu_tmp 10240
scoreboard players operation #dl nu_tmp -= #g nu_tmp
data merge entity @s {Health:1024f,Fire:0s}''')
    fn('hp/spawn', f'''execute positioned ~ ~{-SEAT:.2f} ~ run summon {T} ~ ~ ~ {{Tags:[ms_body,nu_body,nu_nb],NoAI:1b,Silent:1b,NoGravity:1b,PersistenceRequired:1b,DespawnDelay:0,Offers:{{Recipes:[]}},Health:1024f,active_effects:[{{id:"minecraft:invisibility",duration:-1,show_particles:0b}},{{id:"minecraft:fire_resistance",duration:-1,show_particles:0b}},{{id:"minecraft:water_breathing",duration:-1,show_particles:0b}}],attributes:[{{id:"minecraft:max_health",base:1024d}},{{id:"minecraft:scale",base:{9.6*K:.2f}d}},{{id:"minecraft:knockback_resistance",base:1d}}]}}
scoreboard players operation @e[type={T},tag=nu_nb] nu_id = @s nu_id
team join ms_body @e[type={T},tag=nu_nb]
tag @e[type={T},tag=nu_nb] remove nu_nb''')
    fn('hp/gone', 'tp @s ~ -1000 ~\nkill @s')
    fn('hp/hurt', f'''scoreboard players set @s nu_hr {WAIT}
scoreboard players set #2 nu_tmp 2
execute if score @s nu_lg matches 2 run scoreboard players operation #dl nu_tmp /= #2 nu_tmp
scoreboard players operation @s nu_hp -= #dl nu_tmp
execute if score @s nu_hp matches ..0 run return run function nu:hp/die
execute positioned ~ ~{-8*K:.1f} ~ run particle minecraft:electric_spark ~ ~ ~ {1.6*K:.1f} {3.5*K:.1f} {1.6*K:.1f} 0.5 14 force
execute positioned ~ ~{-8*K:.1f} ~ run particle minecraft:lava ~ ~ ~ {1.4*K:.1f} {3*K:.1f} {1.4*K:.1f} 0 3 force
playsound minecraft:entity.iron_golem.hurt player @a ~ ~{-8*K:.1f} ~ 1.5 0.6
scoreboard players set #q nu_tmp 3
scoreboard players set #10 nu_tmp 10
scoreboard players operation #q nu_tmp *= @s nu_hx
scoreboard players operation #q nu_tmp /= #10 nu_tmp
execute if score @s nu_hp <= #q nu_tmp on passengers if entity @s[type=player] run function nu:hp/warn'''+('\n'+g['REACT_'] if g.get('REACT_') else ''))      # 방패로 막는 자세면 절반
    fn('hp/warn', 'title @s times 0 15 5\ntitle @s title ""\ntitle @s subtitle {"text":"경고: 기체 손상 심각","color":"red"}\nplaysound nu:ui player @s ~ ~ ~ 1 0.5')
    fn('hp/die', f'''execute on passengers if entity @s[type=player] run tag @s add nu_wreck
tellraw @a[tag=nu_wreck] {{"text":"기체가 파괴되었습니다. 긴급 탈출!","color":"red"}}
execute positioned ~ ~{-6*K:.1f} ~ run function nu:fx/explosion
execute positioned ~ ~{-14*K:.1f} ~ run function nu:fx/explosion
execute positioned ~ ~{-20*K:.1f} ~ run function nu:fx/explosion
function nu:mech/remove
effect give @a[tag=nu_wreck] minecraft:resistance 6 4 true
effect give @a[tag=nu_wreck] minecraft:slow_falling 10 0 true
tag @a remove nu_wreck''')
