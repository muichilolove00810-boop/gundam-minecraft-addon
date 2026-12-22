# 승하차 연출 (ms_engine.py, datapack.py 공용): 무릎 굽히기 + 가슴에서 내려온 와이어를 타고 오르내리기
# 승강기 = 투명한 item_display(nu_lift), 파일럿이 올라탄다. nu_life 남은 시간, nu_lm 단계(0 와이어 밑으로 이동, 1 상승). 기체 쪽은 nu_bd (연출 중)
# 공중, 변신 상태, 기체가 제거될 때는 연출 없이 바로 타고 내린다
def install(g, tf):
    fn, M, SEAT = g['fn'], g['M'], g['SEAT']; K = SEAT/22.3; ay = (16.6+M.BODY[2][0])*K-SEAT; az = 4.4*K; L = SEAT+ay; up, dn = .9, .75; R = '@e[type=item_display,tag=nu_lr,limit=1]'; Q = '@e[type=marker,tag=nu_lq,limit=1]'
    wire = lambda n: '{translation:[-0.04f,%.2ff,-0.04f],left_rotation:[0f,0f,0f,1f],scale:[0.08f,%.2ff,0.08f],right_rotation:[0f,0f,0f,1f]}' % (-n, n)
    cab = lambda n, d: f'execute as @e[type=block_display,tag=nu_wire] if score @s nu_id = #id nu_id run data merge entity @s {{start_interpolation:0,interpolation_duration:{d},transformation:{wire(n)}}}'
    clear = 'execute as @e[type=block_display,tag=nu_wire] if score @s nu_id = #id nu_id run kill @s'
    def start(kind, at): return f'''scoreboard players set @s nu_bd 120
scoreboard players set @s nu_cr 120
scoreboard players set @s nu_us -1
execute {at} run summon item_display ~ ~ ~ {{Tags:[nu,nu_lift,nu_lnew,nu_l{kind}],teleport_duration:2}}
execute rotated ~ 0 positioned ^ ^{ay:.2f} ^{az:.2f} run summon block_display ~ ~ ~ {{Tags:[nu,nu_wire,nu_lnew],block_state:{{id:"minecraft:gray_concrete"}},view_range:4f,transformation:{wire(.2)}}}
scoreboard players operation @e[tag=nu_lnew] nu_id = @s nu_id
scoreboard players set @e[tag=nu_lnew] nu_life 110
scoreboard players set @e[tag=nu_lnew] nu_lm 0'''
    fn('pilot/lift_call', '''scoreboard players set #occ nu_tmp 0
execute on passengers if entity @s[type=player] run scoreboard players set #occ nu_tmp 1
execute if score @s nu_bd matches 1.. run scoreboard players set #occ nu_tmp 1
execute if score #occ nu_tmp matches 1 run return run tellraw @a[tag=nu_try] {"text":"이미 다른 파일럿이 탑승 중입니다.","color":"red"}
'''+('execute if score @s nu_tf matches 1.. run return run function nu:pilot/mount\n' if tf else '')+'''execute if score @s nu_a matches 1 run return run function nu:pilot/mount
'''+start('up', 'at @a[tag=nu_try,limit=1]')+'''
ride @a[tag=nu_try,limit=1] mount @e[type=item_display,tag=nu_lnew,limit=1]
tag @a[tag=nu_try] add nu_lifting
tag @a[tag=nu_try] add any_pilot
tag @e[tag=nu_lnew] remove nu_lnew
playsound nu:servo player @a ~ ~ ~ 1.6 0.7''')
    fn('lift/start_down', start('dn', f'rotated ~ 0 positioned ^ ^{ay:.2f} ^{az:.2f}')+'''
ride @a[tag=nu_leaving,limit=1] mount @e[type=item_display,tag=nu_lnew,limit=1]
tag @a[tag=nu_leaving] add nu_lifting
tag @a[tag=nu_leaving] add any_pilot
tag @e[tag=nu_lnew] remove nu_lnew
playsound nu:undock player @a ~ ~ ~ 1.2 0.9''')
    fn('lift/tick', f'''scoreboard players remove @s nu_life 1
scoreboard players operation #id nu_id = @s nu_id
tag @e[type=item_display,tag=nu_lr] remove nu_lr
execute as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id run tag @s add nu_lr
execute unless entity {R} run return run function nu:lift/cancel
scoreboard players set #occ nu_tmp 0
execute on passengers if entity @s[type=player] run scoreboard players set #occ nu_tmp 1
execute if score #occ nu_tmp matches 0 run return run function nu:lift/cancel
execute if score @s nu_life matches 108 run function nu:lift/drop
execute if entity @s[tag=nu_lup] run return run function nu:lift/up
function nu:lift/down''')
    fn('lift/drop', cab(round(L, 2), 9))
    fn('lift/up', f'''kill @e[type=marker,tag=nu_lq]
execute at {R} rotated ~ 0 positioned ^ ^{ay:.2f} ^{az:.2f} run summon marker ~ ~ ~ {{Tags:[nu,nu_lq]}}
execute if score @s nu_life matches ..0 run return run function nu:lift/in
execute if score @s nu_lm matches 1 run return run function nu:lift/rise
scoreboard players set #q nu_tmp 0
execute at {Q} positioned ~-0.8 ~-60 ~-0.8 if entity @s[dx=0.6,dy=90,dz=0.6] run scoreboard players set #q nu_tmp 1
execute if score #q nu_tmp matches 0 facing entity {Q} feet rotated ~ 0 run return run tp @s ^ ^ ^0.6
execute if score @s nu_life matches 97.. run return 0
scoreboard players set @s nu_lm 1
{cab(.2, round(L/up))}
playsound minecraft:block.chain.place player @a ~ ~ ~ 1 0.8
playsound nu:servo player @a ~ ~ ~ 1 1.3''')
    fn('lift/rise', f'''tp @s ~ ~{up} ~
execute at {Q} positioned ~-2 ~-0.5 ~-2 if entity @s[dx=3,dy=40,dz=3] run function nu:lift/in''')
    fn('lift/down', f'''execute if score @s nu_life matches 98.. run return 0
execute if score @s nu_life matches ..0 run return run function nu:lift/out
execute unless block ~ ~-0.8 ~ #nu:soft run return run function nu:lift/out
tp @s ~ ~-{dn} ~''')
    fn('lift/in', f'''tag @a remove nu_try
execute on passengers run tag @s[type=player] add nu_try
effect give @a[tag=nu_try] minecraft:blindness 1 0 true
ride @a[tag=nu_try,limit=1] dismount
tag @a[tag=nu_try] remove nu_lifting
tag @a[tag=nu_try] remove any_pilot
{clear}
scoreboard players set {R} nu_bd 0
execute as {R} at @s run function nu:pilot/mount
tag @a remove nu_try
kill @s''')
    fn('lift/free', '''tag @s remove nu_lifting
tag @s remove any_pilot
effect give @s minecraft:slow_falling 2 0 true''')
    fn('lift/out', f'''tag @a remove nu_try
execute on passengers run tag @s[type=player] add nu_try
ride @a[tag=nu_try,limit=1] dismount
execute rotated as {R} rotated ~180 0 align y run tp @a[tag=nu_try] ~ ~1 ~ ~ 0
execute as @a[tag=nu_try] run function nu:lift/free
tag @a remove nu_try
playsound nu:dock player @a ~ ~ ~ 0.8 1.3
particle minecraft:dust_plume ~ ~ ~ 0.4 0.1 0.4 0.05 12 force
function nu:lift/end''')
    fn('lift/cancel', '''execute as @a[tag=nu_lifting] if score @s nu_id = #id nu_id run function nu:lift/free
execute on passengers if entity @s[type=player] run function nu:lift/free
function nu:lift/end''')
    fn('lift/end', f'''{cab(.2, 10)}
execute as @e[type=block_display,tag=nu_wire] if score @s nu_id = #id nu_id run scoreboard players set @s nu_life 12
scoreboard players set {R} nu_bd 0
scoreboard players set {R} nu_cr 14
kill @s''')
    fn('lift/check', '''scoreboard players set #occ nu_tmp 0
execute on vehicle if entity @s[tag=nu_lift] run scoreboard players set #occ nu_tmp 1
execute if score #occ nu_tmp matches 0 run function nu:lift/free''')
    fn('lift/wire', 'scoreboard players remove @s nu_life 1\nexecute if score @s nu_life matches ..0 run kill @s')
TICK = '''execute as @e[type=item_display,tag=nu_lift] at @s run function nu:lift/tick
execute as @a[tag=nu_lifting] run function nu:lift/check
execute as @e[type=block_display,tag=nu_wire] run function nu:lift/wire
kill @e[type=marker,tag=nu_lq]
'''
EJECT = lambda tf, SEAT: f'execute if entity @s[tag=!nu_dead] '+('if score @s nu_tf matches 0 ' if tf else '')+f'if score @s nu_a matches 0 unless block ~ ~{-SEAT-.5:.2f} ~ #nu:soft run return run function nu:pilot/eject_lift\n'
