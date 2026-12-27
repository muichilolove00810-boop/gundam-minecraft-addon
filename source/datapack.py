# 데이터팩 생성기: blender -b --python datapack.py -- <meta.json> <데이터팩 폴더>  (numpy 때문에 블렌더 파이썬으로 실행)
import sys, os, re, glob, json, zlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M, aim, stats, board, hp, space, damage
metaf, dp = [os.path.abspath(a) for a in sys.argv[sys.argv.index('--')+1:][:2]]
meta = json.load(open(metaf)); SEAT = M.SEAT

C = M.CFG
def ns(s):      # 명령은 nu 이름으로 쓰고, 다른 기체는 이름공간만 바꿔 독립적으로 동작시킨다 (효과음은 공용)
    for a, b in (('@CODE@', 'code'), ('@SHIELD@', 'shield'), ('@SUB@', 'subtitle'), ('@TITLE@', 'title')): s = s.replace(a, C[b])
    s = s.replace('@FREE@', 'tag=!any_pilot').replace(" @CD_", "")
    if C['ns'] != 'nu':
        s = re.sub(r'(?<![\w.])(?<!playsound )nu(?!:misc/)(?=[:_,\]])', C['ns'], s)
        for a, b in C.get('recolor', {}).items(): s = s.replace(a, b)
    return s
def w(path, s):
    if path.startswith('nu/'): path = C['ns']+path[2:]
    p = f'{dp}/data/{path}'; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf8', newline='\n').write(ns(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False, indent=1)))
def fn(name, s): s = space.lines(name, hp.lines(name, aim.dedupe(s))); w(f'nu/function/{name}.mcfunction', '\n'.join(('$' if '$(' in l and l.strip()[0] != '$' else '')+l.strip() for l in s.strip().splitlines())+'\n')

def quat(R):
    K = np.array([[R[0,0]-R[1,1]-R[2,2],0,0,0],[R[0,1]+R[1,0],R[1,1]-R[0,0]-R[2,2],0,0],
                  [R[0,2]+R[2,0],R[1,2]+R[2,1],R[2,2]-R[0,0]-R[1,1],0],[R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1],R.trace()]])/3
    q = np.linalg.eigh(K)[1][:,-1]; return q*(1 if q[3] >= 0 else -1)
def snd(n, vol=1, pitch=1, at='~ ~ ~', who='@a'): return f'playsound nu:{n} player {who} {at} {vol} {pitch}'      # 거리는 sounds.json 의 attenuation_distance
f = lambda a: '['+','.join(f'{x:.4f}f' for x in a)+']'
def trans(part, W, k=1):
    R, t, hide = W[part]; m = meta[part]; piv = np.array(M.J[part][2], float)
    p = R@(np.array(m['c'])+piv)+t-[0,SEAT,0]; s = .001 if hide else m['s']*k
    return '{translation:%s,left_rotation:%s,scale:%s,right_rotation:[0f,0f,0f,1f]}' % (f(p), f(quat(R)), f([s]*3))
def full(l='stand', r='stand', s='stand', h='mid', o='stow', v=0, j='off'):
    p = {k: dict(q) for k, q in {**M.LEGS[l], **M.RIGHT[r], **M.LEFT[s], **M.HEAD[h], **M.FUN[o], **M.JET[j]}.items()}; p['_body'] = M.BODY[v]
    lean = M.BODY[v][1]
    if lean:        # 몸을 숙여도 총구는 수평 유지
        if r.startswith('rifle'): x, y_, z = p['uarmR']['r']; p['uarmR']['r'] = (x-lean, y_, z)
        if r.startswith('bazooka') and 'r' in p['bazooka']: x, y_, z = p['bazooka']['r']; p['bazooka']['r'] = (x-lean, y_, z)
    return p
def point(part, p, pose):
    R, t, _ = M.world(pose)[part]; q = R@np.array(p, float)+t-[0,SEAT,0]; return '^%.2f ^%.2f ^%.2f' % tuple(q)

w('../pack.mcmeta', {'pack': {'description': 'RX-93 ν Gundam / MSN-04 Sazabi - 탑승 / 전투', 'min_format': [121,0], 'max_format': 999}})
for t in ('load', 'tick'):
    p = f'{dp}/data/minecraft/tags/function/{t}.json'; old = json.load(open(p))['values'] if os.path.exists(p) else []
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump({'values': old+[f"{C['ns']}:{t}"]}, open(p, 'w'))      # 기체별 항목을 이어 붙인다
opt = lambda L: {'values': [{'id': x, 'required': False} for x in L]}
mc = lambda s: ['minecraft:'+x for x in s.split()]
w('nu/tags/block/soft.json', opt(['#minecraft:air', '#minecraft:replaceable', '#minecraft:flowers', 'minecraft:water']))
w('nu/tags/block/pass.json', opt(['#nu:soft', '#minecraft:leaves', '#minecraft:logs']))
w('nu/tags/entity_type/ignore.json', opt(mc('item experience_orb item_display block_display text_display interaction marker area_effect_cloud falling_block tnt item_frame glow_item_frame painting leash_knot arrow spectral_arrow trident snowball egg ender_pearl fireball small_fireball dragon_fireball wither_skull shulker_bullet llama_spit splash_potion lingering_potion experience_bottle eye_of_ender firework_rocket fishing_bobber lightning_bolt evoker_fangs wind_charge breeze_wind_charge ominous_item_spawner armor_stand minecart chest_minecart hopper_minecart furnace_minecart tnt_minecart spawner_minecart command_block_minecart end_crystal')+['#minecraft:boat']))
w('nu/tags/entity_type/hostile.json', opt(['#minecraft:undead', '#minecraft:raiders']+mc('creeper spider cave_spider enderman endermite silverfish slime magma_cube blaze ghast guardian elder_guardian shulker hoglin piglin_brute warden breeze creaking wither ender_dragon vex evoker vindicator pillager ravager witch illusioner')))
w('nu/tags/entity_type/shots.json', opt(['#minecraft:impact_projectiles']+mc('fireball small_fireball dragon_fireball wither_skull shulker_bullet llama_spit')))
for n, k in dict(f='forward', b='backward', l='left', r='right', j='jump', s='sprint').items():
    w(f'nu/predicate/{n}.json', {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:type_specific/player': {'input': {k: True}}}})

OBJ = 'c5 jt jn hm amb id f b l r j s a ls lt us sw ft wpn c1 c2 c3 c4 life tmp hud ln hs lg gd sp hc tc rk cb cr cl ch pa ap dm bd lm hp hx hr pc0 pc1 pc2 pps'.split()
fn('load', '\n'.join(f'scoreboard objectives add nu_{o} dummy' for o in OBJ)+'''

scoreboard players add #next nu_id 0
scoreboard players add #terrain nu_tmp 0
scoreboard players set #4 nu_tmp 4
tellraw @a [{"text":"['''+C['code']+'''] ","color":"red"},{"text":"'''+C['name']+''' 준비 완료. ","color":"white"},{"text":"[소환하기]","color":"gold","click_event":{"action":"suggest_command","command":"/function nu:summon"}}]''')
fn('terrain_on', 'scoreboard players set #terrain nu_tmp 1\ntellraw @s {"text":"'+C['terrain']+' 지형 파괴: 켜짐","color":"red"}')
fn('terrain_off', 'scoreboard players set #terrain nu_tmp 0\ntellraw @s {"text":"'+C['terrain']+' 지형 파괴: 꺼짐","color":"green"}')

# ---------- 소환 / 제거 ----------
VER = 'nu_v%08x' % zlib.crc32(b''.join(open(os.path.dirname(os.path.abspath(__file__))+f, 'rb').read() for f in ('/kit.py', '/model.py', f'/mech_{M.MECH}.py', '/datapack.py', '/aim.py', '/stats.py', '/board.py', '/hp.py', '/space.py', '/damage.py')))      # 내용이 바뀌면 달라지는 표식
BASE = full('stand', 'stand')
W0 = M.world(BASE)
fn('tick', 'execute as @e[type=item_display,tag=nu_root,tag=!'+VER+'] at @s rotated ~ 0 run function nu:mech/upgrade'+'''
execute as @e[type=item] if items entity @s contents *[custom_data~{nu_w:1b}] run kill @s
execute as @e[type=interaction,tag=nu_seat] if data entity @s interaction at @s run function nu:pilot/board
execute as @a[tag=nu_pilot] run function nu:pilot/check
execute as @e[type=item_display,tag=nu_root] at @s run function nu:mech/tick
execute as @e[type=item_display,tag=nu_shot] at @s run function nu:shot/tick
execute as @e[type=item_display,tag=nu_fx] run function nu:fx/tick
kill @e[type=marker,tag=nu_aim]
kill @e[type=marker,tag=nu_mz]
'''+board.TICK)
def disp(p): return '{id:"minecraft:item_display",Tags:[nu,nu_part,nu_p_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"nu:%s"}},brightness:{sky:15,block:3},view_range:4f,teleport_duration:2,transformation:%s}' % (p, p.lower(), trans(p, W0))
fn('summon', 'execute at @s rotated ~ 0 positioned ^ ^ ^16 rotated ~180 0 positioned over motion_blocking_no_leaves run function nu:spawn_here')
fn('spawn_here', f'''summon item_display ~ ~{SEAT} ~ {{Tags:[nu,nu_root,nu_new,{VER}],teleport_duration:2,Passengers:[{','.join(map(disp, M.ORDER))}]}}
scoreboard players add #next nu_id 1
execute as @e[type=item_display,tag=nu_new] run function nu:spawn_init
playsound nu:dock player @a ~ ~ ~ 2 0.8
particle minecraft:white_smoke ~ ~1 ~ 4 0.5 4 0.05 60 force''')
fn('spawn_init', 'scoreboard players operation @s nu_id = #next nu_id\n'+'\n'.join(f'scoreboard players set @s nu_{o} 0' for o in OBJ if o not in ('id', 'tmp', 'life'))+'''
scoreboard players set @s nu_hc 1
rotate @s ~ 0
execute on passengers run rotate @s ~ 0
tag @s remove nu_new
execute at @s run function nu:mech/seat
function nu:paint/grey0
function nu:paint/apply''')
fn('mech/seat', f'''execute positioned ~ ~-{SEAT} ~ run summon interaction ~ ~ ~ {{Tags:[nu,nu_seat,nu_newseat],width:7f,height:9f,response:1b}}
scoreboard players operation @e[type=interaction,tag=nu_newseat] nu_id = @s nu_id
tag @e[type=interaction,tag=nu_newseat] remove nu_newseat''')
fn('mech/upgrade', f'''function nu:mech/remove
execute positioned ~ ~{-SEAT} ~ run function nu:spawn_here
tellraw @a[distance=..128] {{"text":"[@CODE@] 기체를 새 버전으로 교체했습니다.","color":"gray"}}''')
fn('remove', 'execute as @e[type=item_display,tag=nu_root,sort=nearest,limit=1] at @s run function nu:mech/remove')
fn('mech/remove', '''tag @s add nu_dead
scoreboard players operation #id nu_id = @s nu_id
execute on passengers if entity @s[type=player] run ride @s dismount
execute as @a[tag=nu_pilot] if score @s nu_id = #id nu_id run function nu:pilot/leave
execute as @e[type=interaction,tag=nu_seat] if score @s nu_id = #id nu_id run kill @s
execute on passengers unless entity @s[type=player] run kill @s
kill @s''')

# ---------- 탑승 / 전용 장비 ----------
ITEMS = C['items']
def weapon_item(k, model, name, color):
    d = stats.damage(dict(id=M.MECH, h=22), dict(stats.NU, **(stats.SZ if M.MECH == 'sazabi' else {}))[k])
    return 'minecraft:warped_fungus_on_a_stick[custom_data={nu_w:1b,nu:"%s"},item_model="nu:%s",custom_name={"text":"%s","color":"%s","italic":false},lore=[{"text":"우클릭: 공격","color":"gray","italic":false},{"text":"대미지 %d","color":"red","italic":false}],max_stack_size=1,unbreakable={},enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:unbreakable","minecraft:enchantments"]}]' % (k, model, name, color, d)
def shield_item(scr): return 'minecraft:paper[custom_data={nu_w:1b,nu:"shield"},item_model="nu:shield",equippable={slot:"offhand",camera_overlay:"nu:misc/display",equip_sound:"minecraft:intentionally_empty",swappable:false},custom_model_data={strings:["%s"]},custom_name={"text":"@SHIELD@","color":"white","italic":false},lore=[{"text":"날아오는 공격을 자동으로 막음","color":"gray","italic":false},{"text":"F: 방패 들어올리기","color":"gray","italic":false}],max_stack_size=1,enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:enchantments"]}]' % scr
# ---------- 도색 (공용 엔진 ms_engine.py 와 같은 쓰임새). 상태는 점수: pc0~2 = 부위 색, pps = 고른 부위 ----------
import classes as CLX
PI = meta.get('_paint') or {'slots': [], 'orig': [], 'neu': 230}; NUBASE = 30*len(CLX.order(os.path.dirname(os.path.abspath(__file__))+'/meta_orig'))+M.MECHS.index(M.MECH)*30      # 셰이더 표: 공용 등급들 다음 (pack.py)
assert NUBASE+30 <= 511
GREY = [0xC3C6CB, 0x8C9299, 0xA9AEB5]; ORIG = (PI['orig']+GREY)[:3] if PI['orig'] else GREY; PSLOT = ['주 색', '보조 색', '포인트 색']
PDYE = [('white', '하얀색', 0xF0F0EE), ('light_gray', '회백색', 0xA8ACB2), ('gray', '회색', 0x5E636B), ('black', '검은색', 0x26282E), ('brown', '갈색', 0x7A5230), ('red', '빨간색', 0xC22F35), ('orange', '주황색', 0xE8792A), ('yellow', '노란색', 0xE9B52C),
        ('lime', '연두색', 0x7BC83A), ('green', '초록색', 0x4E6A34), ('cyan', '청록색', 0x1E969A), ('light_blue', '하늘색', 0x5AB4E6), ('blue', '파란색', 0x2B4C9B), ('purple', '보라색', 0x6E3FA6), ('magenta', '자홍색', 0xC850B4), ('pink', '분홍색', 0xE38FB0)]
def pcode(i): code = NUBASE+i; return ((code & 7) << 16 | (code >> 3 & 7) << 8 | code >> 6)-0x070707
setpc = lambda L: '\n'.join(f'scoreboard players set @s nu_pc{i} {c}' for i, c in enumerate(L))
w('nu/tags/item/paint.json', {'values': [f'minecraft:{k}_dye' for k, _, _ in PDYE]+['minecraft:glow_ink_sac', 'minecraft:clay_ball']})
fn('paint/v', '\n'.join(f'''scoreboard players operation #x nu_tmp = #{ch} nu_tmp
scoreboard players operation #x nu_tmp *= #m nu_tmp
scoreboard players operation #x nu_tmp /= #1000 nu_tmp
scoreboard players operation #x nu_tmp < #255 nu_tmp
scoreboard players operation #x nu_tmp /= #8 nu_tmp
scoreboard players operation #x nu_tmp *= #8 nu_tmp
scoreboard players add #x nu_tmp 7
scoreboard players operation #v{ch} nu_tmp = #x nu_tmp''' for ch in 'rgb')+'''
scoreboard players operation #v nu_tmp = #vr nu_tmp
scoreboard players operation #v nu_tmp *= #65536 nu_tmp
scoreboard players operation #vg nu_tmp *= #256 nu_tmp
scoreboard players operation #v nu_tmp += #vg nu_tmp
scoreboard players operation #v nu_tmp += #vb nu_tmp''')
fn('paint/calc', f'execute unless score @s nu_pc0 matches -2147483648.. run function nu:paint/orig0\n'+'\n'.join(f'scoreboard players set #{n} nu_tmp {n}' for n in (65536, 256, 1000, 255, 8))+f'\nscoreboard players set #m nu_tmp {round(255/PI["neu"]*1000)}\n'+'\n'.join(f'''scoreboard players operation #r nu_tmp = @s nu_pc{s}
scoreboard players operation #r nu_tmp /= #65536 nu_tmp
scoreboard players operation #g nu_tmp = @s nu_pc{s}
scoreboard players operation #g nu_tmp /= #256 nu_tmp
scoreboard players operation #g nu_tmp %= #256 nu_tmp
scoreboard players operation #b nu_tmp = @s nu_pc{s}
scoreboard players operation #b nu_tmp %= #256 nu_tmp
function nu:paint/v
execute store result storage nu:pt v.a{s} int 1 run scoreboard players get #v nu_tmp''' for s in range(3)))
fn('paint/apply', 'function nu:paint/calc\nfunction nu:paint/set with storage nu:pt v')      # 표식 없는 칠 (소환, 내릴 때)
fn('paint/set', '$execute on passengers if entity @s[tag=nu_part] run data merge entity @s {brightness:{sky:15,block:3},item:{components:{"minecraft:custom_model_data":{colors:[16777215,$(a0),$(a1),$(a2)]}}}}')
fn('paint/mark', 'function nu:paint/apply\n'+'\n'.join(f'execute on passengers if entity @s[tag=nu_p_{p}] run function nu:paint/mk {{l:2,b:{pcode(i)}}}' for i, p in enumerate(M.ORDER)))      # 조종 중: 칠 + 조종석 시점 표식
fn('paint/mk', '''$data merge entity @s {brightness:{sky:15,block:$(l)}}
data modify storage nu:pt c set from entity @s item.components."minecraft:custom_model_data".colors
data modify storage nu:pt o set value []
$scoreboard players set #pb nu_tmp $(b)
function nu:paint/mk_l
data modify entity @s item.components."minecraft:custom_model_data".colors set from storage nu:pt o''')
fn('paint/mk_l', '''execute unless data storage nu:pt c[0] run return 0
execute store result score #pv nu_tmp run data get storage nu:pt c[0]
scoreboard players operation #pv nu_tmp += #pb nu_tmp
data modify storage nu:pt o append value 0
execute store result storage nu:pt o[-1] int 1 run scoreboard players get #pv nu_tmp
data remove storage nu:pt c[0]
function nu:paint/mk_l''')
fn('paint/orig0', setpc(ORIG)); fn('paint/grey0', setpc(GREY)+'\nscoreboard players set @s nu_pps 0')
fn('paint/try', '''execute as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id at @s run function nu:paint/use
tag @a remove nu_try''')
SAY = lambda s: '\n'.join(f'execute if score #ps nu_tmp matches {i} run title @a[tag=nu_try] actionbar [{{"text":"도색 부위: ","color":"gray"}},{{"text":"{n} ({i+1}/3)","color":"white"}}{s}]' for i, n in enumerate(PSLOT))
fn('paint/use', '''scoreboard players operation #ps nu_tmp = @s nu_pps
scoreboard players set #pk nu_tmp 0
execute as @a[tag=nu_try] if predicate {type:"minecraft:entity_properties",entity:"this",predicate:{flags:{is_sneaking:true}}} run scoreboard players set #pk nu_tmp 1
execute if score #pk nu_tmp matches 1 run return run function nu:paint/next
execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:glow_ink_sac run return run function nu:paint/orig
execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:clay_ball run return run function nu:paint/grey
'''+'\n'.join(f'execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:{k}_dye run return run function nu:paint/dye {{c:{c},n:"{n}"}}' for k, n, c in PDYE))
fn('paint/next', '''scoreboard players add #ps nu_tmp 1
execute if score #ps nu_tmp matches 3.. run scoreboard players set #ps nu_tmp 0
scoreboard players operation @s nu_pps = #ps nu_tmp
playsound minecraft:ui.button.click player @a[tag=nu_try] ~ ~ ~ 0.6 1.4
'''+SAY(',{"text":"  (웅크리고 우클릭: 다음 부위)","color":"dark_gray"}'))
PDONE = lambda say: f'''execute as @a[tag=nu_try,gamemode=!creative] run item modify entity @s weapon.mainhand {{type:"minecraft:set_count",count:-1,add:true}}
playsound minecraft:item.dye.use player @a ~ ~ ~ 2 0.9
playsound minecraft:block.lava.extinguish player @a ~ ~ ~ 0.6 1.6
particle minecraft:cloud ~ ~-11 ~ 3 6 3 0.02 30 force
title @a[tag=nu_try] actionbar {say}
function nu:paint/apply'''
fn('paint/dye', '''$scoreboard players set #pcv nu_tmp $(c)
'''+'\n'.join(f'execute if score #ps nu_tmp matches {i} run scoreboard players operation @s nu_pc{i} = #pcv nu_tmp' for i in range(3))+'\n'+PDONE('[{"text":"도색: ","color":"gray"},{"text":"$(n)","color":"white"}]'))
fn('paint/orig', 'function nu:paint/orig0\n'+PDONE('{"text":"원작 도색으로 되돌렸습니다","color":"gold"}'))
fn('paint/grey', setpc(GREY)+'\n'+PDONE('{"text":"도색을 벗겨 회색으로","color":"gray"}'))
HAS = lambda slot, k: 'items entity @s %s *[custom_data~{nu:"%s"}]' % (slot, k)
fn('pilot/board', '''scoreboard players operation #id nu_id = @s nu_id
tag @a remove nu_try
execute on target run tag @s add nu_try
data remove entity @s interaction
execute as @a[tag=nu_try] if items entity @s weapon.mainhand #nu:paint run return run function nu:paint/try
execute if entity @a[tag=nu_try,@FREE@] as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id at @s run function nu:pilot/lift_call
tag @a remove nu_try''')
fn('pilot/mount', '''scoreboard players set #occ nu_tmp 0
execute on passengers if entity @s[type=player] run scoreboard players set #occ nu_tmp 1
execute if score #occ nu_tmp matches 1 run return run tellraw @a[tag=nu_try] {"text":"이미 다른 파일럿이 탑승 중입니다.","color":"red"}
ride @a[tag=nu_try,limit=1] mount @s
execute on passengers if entity @s[type=player,tag=nu_try] run scoreboard players set #occ nu_tmp 1
execute if score #occ nu_tmp matches 0 run return fail
execute as @e[type=interaction,tag=nu_seat] if score @s nu_id = #id nu_id run kill @s
function nu:paint/mark
scoreboard players set @s nu_us -1
scoreboard players set @s nu_cr 14
execute as @a[tag=nu_try,limit=1] at @s run function nu:pilot/setup''')
fn('pilot/setup', '''tag @s add nu_pilot
tag @s add any_pilot
scoreboard players set @s nu_lm 22
scoreboard players operation @s nu_id = #id nu_id
scoreboard players set @s ms_use 0
execute store result storage nu:tmp a.id int 1 run scoreboard players get @s nu_id
function nu:inv/save with storage nu:tmp a
function nu:pilot/kit
effect give @s minecraft:resistance infinite 4 true
effect give @s minecraft:fire_resistance infinite 0 true
effect give @s minecraft:water_breathing infinite 0 true
effect give @s minecraft:invisibility infinite 0 true
attribute @s minecraft:camera_distance modifier remove nu:cockpit
attribute @s minecraft:camera_distance modifier add nu:cockpit 28 add_value
title @s times 5 50 10
title @s subtitle {"text":"@SUB@","color":"gray"}
title @s title {"text":"@TITLE@","color":"white"}
tellraw @s [{"text":"[조종] ","color":"gold"},{"text":"WASD 이동 · 스페이스 상승 · Ctrl 부스트 · 우클릭 공격 · 1~5 무기 전환 · F 방패 · Shift 하차 · F5 시점","color":"white"}]
playsound nu:boot player @a ~ ~ ~ 1 1
playsound nu:dock player @a ~ ~ ~ 1 0.9''')
# 원래 핫바 1~5번과 보조손을 저장했다가 내릴 때 되돌린다
slots = [(f's{i}', f'hotbar.{i}', 'Inventory[{Slot:%db}]' % i) for i in (0, 1, 2, 3, 4, 8)]+[('off', 'weapon.offhand', 'equipment.offhand')]
fn('inv/save', '$execute if data storage nu:inv p$(id).x run return 0\n$data modify storage nu:inv p$(id).x set value 1b\n'+'\n'.join(f'$data modify storage nu:inv p$(id).{k} set from entity @s {src}\n$data remove storage nu:inv p$(id).{k}.Slot' for k, _, src in slots)+'\n'+'\n'.join(f'item replace entity @s {sl} with minecraft:air' for _, sl, _ in slots))
fn('inv/load', '$execute unless data storage nu:inv p$(id).x run return 0\n'+'\n'.join(f'item replace entity @s {sl} with minecraft:air\n$execute if data storage nu:inv p$(id).{k} run function nu:inv/put {{id:$(id),k:"{k}",slot:"{sl}"}}' for k, sl, _ in slots)+'\n$data remove storage nu:inv p$(id)')
fn('inv/put', '''summon item_display ~ ~ ~ {Tags:[nu,nu_itmp]}
$data modify entity @e[type=item_display,tag=nu_itmp,limit=1] item set from storage nu:inv p$(id).$(k)
$item replace entity @s $(slot) from entity @e[type=item_display,tag=nu_itmp,limit=1] contents
kill @e[type=item_display,tag=nu_itmp]''')
fn('pilot/kit', f'''execute unless {HAS('weapon.offhand','shield')} unless {HAS('weapon.mainhand','shield')} run function nu:pilot/kit_shield
'''+'\n'.join(f'execute unless items entity @s hotbar.{i} * run item replace entity @s hotbar.{i} with {weapon_item(*it)}' for i, it in enumerate(ITEMS)))
fn('pilot/kit_shield', f'''clear @s *[custom_data~{{nu_w:1b}}]
execute unless items entity @s weapon.offhand * run item replace entity @s weapon.offhand with {shield_item('none')}
scoreboard players set #rescr nu_tmp 1''')
for i_, (t_, x_) in enumerate(((21, 'boot0'), (16, 'boot1'), (11, 'boot2'), (6, 'boot3'), (1, 'display'))): BOOT_ = globals().get('BOOT_', '')+f'\nexecute if score @s nu_lm matches {t_} run item modify entity @s weapon.offhand {{type:"minecraft:set_components",components:{{"minecraft:equippable":{{slot:"offhand",camera_overlay:"nu:misc/{x_}",equip_sound:"minecraft:intentionally_empty",swappable:false}}}}}}'
fn('pilot/bootscr', 'scoreboard players remove @s nu_lm 1\nexecute unless items entity @s weapon.offhand *[custom_data~{nu:"shield"}] run return 0'+BOOT_)      # 모니터 켜지는 연출
fn('pilot/check', '''execute if score @s nu_lm matches 1.. run function nu:pilot/bootscr
scoreboard players set @s nu_tmp 0
tag @s add nu_chk
execute on vehicle if entity @s[tag=nu_root] run scoreboard players set @a[tag=nu_chk] nu_tmp 1
tag @s remove nu_chk
execute if score @s nu_tmp matches 0 unless data entity @s {Health:0f} at @s run function nu:pilot/leave''')
fn('pilot/leave', 'tag @s remove nu_pilot\ntag @s remove any_pilot\nclear @s *[custom_data~{nu_w:1b}]\n'+'\n'.join('clear @s minecraft:warped_fungus_on_a_stick[custom_data~{nu:"%s"}]' % i[0] for i in ITEMS)+'''
execute store result storage nu:tmp a.id int 1 run scoreboard players get @s nu_id
function nu:inv/load with storage nu:tmp a
effect clear @s minecraft:resistance
effect clear @s minecraft:fire_resistance
effect clear @s minecraft:water_breathing
effect clear @s minecraft:invisibility
effect give @s minecraft:slow_falling 3 0 true
attribute @s minecraft:camera_distance modifier remove nu:cockpit
title @s actionbar ""
tag @s add nu_leaving
scoreboard players operation #id nu_id = @s nu_id
execute as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id at @s run function nu:pilot/eject
tag @s remove nu_leaving''')
board.install(globals(), False)
K_ = SEAT/22.3; damage.install(globals(), 'dmg'); damage.unit(globals(), 'dmg', M.MECH, set(meta), M.world(full()), lambda p: f'nu:{p.lower()}', set())
hp.install(globals(), f'scoreboard players set @s nu_hx {stats.hp(dict(id=M.MECH, h=22))*10}')
import equip; equip.install(globals(), M.MECH); EQKIT = {}
fn('pilot/eject', board.EJECT(False, SEAT)+'''execute rotated ~ 0 positioned ^ ^ ^9 positioned over motion_blocking_no_leaves run tp @a[tag=nu_leaving] ~ ~ ~ ~180 0
function nu:paint/apply
scoreboard players set @s nu_cr 16
scoreboard players set @s nu_us -1
function nu:mech/seat''')
fn('pilot/eject_lift', '''function nu:paint/apply
scoreboard players set @s nu_cr 16
scoreboard players set @s nu_us -1
function nu:mech/seat
function nu:lift/start_down''')

# ---------- 포즈: pose/<몸 변형 0~2>/<이름>, set/<이름> 이 현재 변형을 골라 적용 ----------
LP = [p for p in M.ORDER if p[:-1] in ('thigh', 'shin', 'foot')]; FP = [f'funnel{i}' for i in range(6)]
RP = ['uarmR', 'farmR', 'rifle', 'saber', 'blade', 'bazooka']; SP = ['uarmL', 'farmL', 'shield']
def posefn(name, parts, kw, dur):
    for v in M.BODY:
        pose = full(**kw, v=v)
        if v == 1: pose['head'] = dict(r=(M.HEAD[kw.get('h', 'mid')]['head']['r'][0]-14, 0, 0))     # 전경 자세에서도 정면 응시
        W = M.world(pose)
        fn(f'pose/{v}/{name}', '\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (p, dur, trans(p, W)) for p in parts))
    fn(f'set/{name}', '\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/{v}/{name}' for v in M.BODY))
posefn('body', M.BODYPARTS, {}, 6)
for k in M.LEGS: posefn('leg_'+k, LP, dict(l=k), {'walk': 10, 'clim': 8, 'crou': 6, 'fly_': 20}.get(k[:4], 7))
RD = {'rifle_k': 1, 'bazooka_k': 1, 'swing_a': 4, 'swing_b': 3, 'swing_c': 4, 'swing_d': 3, 'idle': 28, 'arm_a': 20, 'arm_b': 20}
for k in M.RIGHT: posefn('r_'+k, RP, dict(r=k), 1 if k in ('rch_saber', 'rch_rifle', 'rch_bazooka') else RD.get(k, 6))
for k in ('rifle', 'bazooka', 'saber'): posefn(f'r_go_{k}', RP, dict(r='rch_'+k), 6); posefn(f'r_put_{k}', RP, dict(r='rce_'+k), 1)
for k in M.LEFT: posefn('l_'+k, SP, dict(s=k), {'idle': 28, 'arm_a': 20, 'arm_b': 20, 'guard': 4, 'guard_k': 1}.get(k, 6))
posefn('r_relax', RP, dict(r='stand'), 28); posefn('l_relax', SP, dict(s='stand'), 28)
for k in M.HEAD: posefn('h_'+k, ['head'], dict(h=k), 1 if k == 'shake' else 8)
for k in M.FUN: posefn('f_'+k, FP, dict(o=k), {'stow': 12, 'launch': 9}.get(k, 20))

for v in M.BODY:
    for k in M.JET: fn(f'pose/{v}/j_{k}', 'execute on passengers if entity @s[tag=nu_p_jet] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (1 if k == 'off' else 2, trans('jet', M.world(full(v=v, j=k)), M.JET[k]['jet'].get('k', 1))))
for k in M.JET: fn(f'set/j_{k}', '\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/{v}/j_{k}' for v in M.BODY))
# ---------- 기체 틱 ----------
fn('mech/tick', '''tag @a remove nu_me
execute on passengers if entity @s[type=player] run tag @s add nu_me
scoreboard players set #p nu_tmp 0
execute if entity @a[tag=nu_me] run scoreboard players set #p nu_tmp 1
execute if score @s nu_bd matches 1.. run scoreboard players remove @s nu_bd 1
function nu:mech/input
execute if score #p nu_tmp matches 1 run function nu:mech/steer
function nu:mech/move
execute at @s run function nu:mech/vertical
execute if score #p nu_tmp matches 0 at @s run function nu:mech/idle_seat
execute at @s run function nu:mech/anim
function nu:mech/weapons
tag @a remove nu_me''')
fn('mech/input', '\n'.join(f'execute store success score @s nu_{k} if entity @a[tag=nu_me,predicate=nu:{k}]' for k in 'fblrjs'))
fn('mech/steer', '''execute rotated as @a[tag=nu_me,limit=1] rotated ~ 0 positioned ^ ^ ^1 rotated as @s rotated ~ 0 positioned ^ ^ ^3 run rotate @s facing ~ ~ ~
execute at @s on passengers if entity @s[type=item_display] run rotate @s ~ 0''')
fn('mech/idle_seat', f'''scoreboard players operation #id nu_id = @s nu_id
execute as @e[type=interaction,tag=nu_seat,distance=..80] if score @s nu_id = #id nu_id run tp @s ~ ~-{SEAT} ~''')
fn('mech/move', '''execute if score @s nu_cl matches 1.. run scoreboard players remove @s nu_cl 1
execute if score @s nu_ch matches 1.. run scoreboard players remove @s nu_ch 1
scoreboard players set #sl nu_tmp 0
execute if score @s nu_f matches 1 at @s rotated ~ 0 run function nu:mech/go
scoreboard players set #sl nu_tmp 1
execute if score @s nu_b matches 1 at @s rotated ~180 0 run function nu:mech/go
execute if score @s nu_l matches 1 at @s rotated ~-90 0 run function nu:mech/go
execute if score @s nu_r matches 1 at @s rotated ~90 0 run function nu:mech/go''')
STEP = 7.4      # 넘어갈 수 있는 높이 = 22m 의 1/3
fn('mech/go', f'''execute unless block ^ ^{-SEAT+STEP:.2f} ^2.8 #nu:pass run return 0
execute unless block ^ ^{-SEAT+12:.2f} ^2.8 #nu:pass run return 0
scoreboard players set #h nu_tmp 0
'''+'\n'.join(f'execute unless block ^ ^{-SEAT+.3+k:.2f} ^2.8 #nu:pass run scoreboard players set #h nu_tmp {k+1}' for k in range(7))+'''
execute if score #h nu_tmp matches 1.. run return run function nu:mech/climb
execute if score @s nu_s matches 1 if score #sl nu_tmp matches 0 run return run tp @s ^ ^ ^1.15
execute if score @s nu_s matches 1 run return run tp @s ^ ^ ^0.85
execute if score #sl nu_tmp matches 0 run return run tp @s ^ ^ ^0.42
tp @s ^ ^ ^0.32''')
fn('mech/climb', '''scoreboard players set @s nu_cl 10
execute if score #h nu_tmp matches 2.. run scoreboard players set @s nu_ch 12
execute if score @s nu_s matches 1 run return run tp @s ^ ^1.2 ^0.3
tp @s ^ ^0.55 ^0.12''')
y = lambda o: f'~{-SEAT+o:.2f}'
space.install(globals())
fn('mech/vertical', f'''scoreboard players set @s nu_a 0
execute if score @s nu_j matches 1 if block ~ ~3 ~ #nu:pass run return run function nu:mech/rise
execute unless block ~ {y(.06)} ~ #nu:pass run return run tp @s ~ ~0.5 ~
execute if score @s nu_cl matches 1.. run return 0
execute {' '.join(f'if block ~ {y(-d)} ~ #nu:pass' for d in (.6,1.6,2.6,3.6,4.6,5.6,6.6,7.4))} run function nu:mech/airborne
execute if block ~ {y(-.6)} ~ #nu:pass if block ~ {y(-.3)} ~ #nu:pass run return run tp @s ~ ~-0.6 ~
execute if block ~ {y(-.3)} ~ #nu:pass run return run tp @s ~ ~-0.3 ~
execute if block ~ {y(-.1)} ~ #nu:pass run return run tp @s ~ ~-0.1 ~
execute if score @s nu_pa matches 1 run function nu:mech/land''')
fn('mech/airborne', '''scoreboard players set @s nu_a 1
scoreboard players set @s nu_pa 1
function nu:mech/jet''')
fn('mech/rise', '''scoreboard players set @s nu_a 1
scoreboard players set @s nu_pa 1
execute unless score @s nu_ls matches 2 run playsound nu:jet_start player @a ~ ~-5 ~ 1 1
tp @s ~ ~0.8 ~
function nu:mech/jet''')
fn('mech/land', '''scoreboard players set @s nu_pa 0
scoreboard players set @s nu_cr 9
particle minecraft:dust_plume ~ ~-22 ~ 3.5 0.2 3.5 0.25 90 force
particle minecraft:campfire_cosy_smoke ~ ~-22 ~ 3.5 0.1 3.5 0.05 30 force
playsound nu:land player @a ~ ~-20 ~ 1 1
function nu:weapon/landing
function nu:fx/impact''')
# 추진: 화염 모델 깜빡임 + 열기 + 바닥이 가까우면 흙먼지
fn('mech/jet', f'''execute if score @s nu_jt matches ..0 run {snd('jet_start', .8, 1.1, '~ ~-5 ~')}
scoreboard players set @s nu_jt 3''')
ND = [point('torso', (q*C['jetdust'][0], *C['jetdust'][1:]), full()) for q in (-1, 1)]
fn('mech/jet_tick', '''scoreboard players remove @s nu_jt 1
execute if score @s nu_jt matches 0 run return run function nu:set/j_off
scoreboard players add @s nu_jn 1
execute if score @s nu_jn matches 24.. run scoreboard players set @s nu_jn 0
execute if score @s nu_jn matches 0 run '''+snd('jet_loop', 1, 1, '~ ~-5 ~')+'''
scoreboard players operation #j nu_tmp = @s nu_jn
scoreboard players operation #j nu_tmp %= #4 nu_tmp
execute if score #j nu_tmp matches 0 run function nu:set/j_a
execute if score #j nu_tmp matches 2 run function nu:set/j_b
'''+'\n'.join(f'execute rotated ~ 0 run particle minecraft:smoke {p} 0.25 0.4 0.25 0.05 3 force\nexecute rotated ~ 0 run particle minecraft:small_flame {p} 0.2 0.3 0.2 0.06 3 force' for p in ND)+f'''
execute positioned ~ ~{-SEAT} ~ unless block ~ ~-1.2 ~ #nu:pass run function nu:fx/dust
execute positioned ~ ~{-SEAT} ~ if block ~ ~-1.2 ~ #nu:pass unless block ~ ~-5 ~ #nu:pass run function nu:fx/dust''')
fn('fx/dust', '''particle minecraft:dust_plume ~ ~0.1 ~ 3 0.1 3 0.18 8 force
particle minecraft:campfire_cosy_smoke ~ ~0.2 ~ 3 0.1 3 0.03 2 force''')
# 발밑 블록 조각 (재질별 파편 이펙트)
DEB = 'grass_block dirt stone sand snow_block deepslate gravel terracotta netherrack end_stone oak_planks'.split()
fn('fx/debris', '\n'.join(f'execute if block ~ ~ ~ minecraft:{b} run return run particle minecraft:block{{block_state:"minecraft:{b}"}} ~ ~1.2 ~ 2 0.3 2 0.3 70 force' for b in DEB)+'\nparticle minecraft:block{block_state:"minecraft:stone"} ~ ~1.2 ~ 2 0.3 2 0.3 50 force')
fn('fx/impact', f'execute positioned ~ ~{-SEAT-.6:.2f} ~ run function nu:fx/debris\nexecute positioned ~ ~{-SEAT+.5:.2f} ~ run particle minecraft:gust ~ ~ ~ 2 0.1 2 0 5 force')
# 다리 상태: 0 서기 1 걷기 2 비행/부스트 3 넘어가기 4 웅크림 / 몸 변형: 0 기본 1 전경 2 웅크림
fn('mech/anim', '''execute if score @s nu_cr matches 1.. run scoreboard players remove @s nu_cr 1
scoreboard players set #m nu_tmp 0
'''+'\n'.join(f'execute if score @s nu_{k} matches 1 run scoreboard players set #m nu_tmp 1' for k in 'fblr')+'''
scoreboard players operation #d nu_tmp = #m nu_tmp
scoreboard players set #v nu_tmp 0
execute if score #m nu_tmp matches 1 if score @s nu_s matches 1 run scoreboard players set #d nu_tmp 2
execute if score @s nu_a matches 1 run scoreboard players set #d nu_tmp 2
execute if score #d nu_tmp matches 2 if score @s nu_f matches 1 run scoreboard players set #v nu_tmp 1
execute if score #d nu_tmp matches 1 if score @s nu_ch matches 1.. run scoreboard players set #d nu_tmp 3
execute if score @s nu_cr matches 1.. unless score @s nu_a matches 1 run scoreboard players set #v nu_tmp 2
execute if score #v nu_tmp matches 2 run scoreboard players set #d nu_tmp 4
execute if score #d nu_tmp matches 2 if score @s nu_a matches 0 run function nu:mech/jet
execute unless score #v nu_tmp = @s nu_ln run function nu:mech/variant
execute unless score #d nu_tmp = @s nu_ls run function nu:mech/legs_change
execute if score @s nu_ls matches 0 run function nu:mech/idle
execute if score @s nu_ls matches 1 run function nu:mech/walk
execute if score @s nu_ls matches 2 run function nu:mech/hover
execute if score @s nu_ls matches 3 run function nu:mech/climb_anim
execute if score @s nu_jt matches 1.. run function nu:mech/jet_tick
function nu:mech/head''')
fn('mech/variant', '''scoreboard players operation @s nu_ln = #v nu_tmp
function nu:set/body
scoreboard players set @s nu_ls -1
scoreboard players set @s nu_hs -1
scoreboard players set @s nu_lg -1
scoreboard players set @s nu_us -1
execute if score @s nu_ft matches 0 run function nu:set/f_stow''')
fn('mech/legs_change', '''execute if score @s nu_ls matches 0..1 if score @s nu_us matches 0 run scoreboard players set @s nu_us -1
execute if score @s nu_ls matches 0..1 if score @s nu_us matches 5 run scoreboard players set @s nu_us -1
execute if score @s nu_ls matches 0..1 if score @s nu_lg matches 0 run scoreboard players set @s nu_lg -1
scoreboard players operation @s nu_ls = #d nu_tmp
scoreboard players set @s nu_lt 0
execute if score @s nu_ls matches 0 run function nu:set/leg_stand
execute if score @s nu_ls matches 2 run function nu:set/leg_fly
execute if score @s nu_ls matches 4 run function nu:set/leg_crouch''')
fn('mech/idle', '''scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 70.. run scoreboard players set @s nu_lt 10
execute if score @s nu_sp matches 0 if score @s nu_us matches 0 if score @s nu_lt matches 12 run function nu:set/r_idle
execute if score @s nu_sp matches 0 if score @s nu_us matches 0 if score @s nu_lt matches 41 run function nu:set/r_relax
execute if score @s nu_lg matches 0 if score @s nu_lt matches 12 run function nu:set/l_idle
execute if score @s nu_lg matches 0 if score @s nu_lt matches 41 run function nu:set/l_relax''')
fn('mech/walk', '''execute if score @s nu_lt matches 0 run function nu:set/leg_walk_a
execute if score @s nu_lt matches 10 run function nu:set/leg_walk_b
execute if score @s nu_lt matches 20 run function nu:set/leg_walk_c
execute if score @s nu_lt matches 30 run function nu:set/leg_walk_d
execute if score @s nu_sp matches 0 if score @s nu_us matches 0 if score @s nu_lt matches 0 run function nu:set/r_arm_b
execute if score @s nu_sp matches 0 if score @s nu_us matches 0 if score @s nu_lt matches 20 run function nu:set/r_arm_a
execute if score @s nu_lg matches 0 if score @s nu_lt matches 0 run function nu:set/l_arm_b
execute if score @s nu_lg matches 0 if score @s nu_lt matches 20 run function nu:set/l_arm_a
execute if score @s nu_lt matches 9 run function nu:mech/step_l
execute if score @s nu_lt matches 29 run function nu:mech/step_r
execute if score @s nu_lt matches 1 run playsound nu:servo player @a ~ ~-12 ~ 0.7 0.8
execute if score @s nu_lt matches 21 run playsound nu:servo player @a ~ ~-12 ~ 0.7 0.9
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 40.. run scoreboard players set @s nu_lt 0''')
fn('mech/hover', '''scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 20 run function nu:set/leg_fly_b
execute if score @s nu_lt matches 40 run function nu:set/leg_fly
execute if score @s nu_lt matches 40.. run scoreboard players set @s nu_lt 0''')
fn('mech/climb_anim', '''execute if score @s nu_lt matches 0 run function nu:set/leg_climb_a
execute if score @s nu_lt matches 9 run function nu:set/leg_climb_b
execute if score @s nu_lt matches 0 run playsound nu:servo player @a ~ ~-12 ~ 1 0.7
execute if score @s nu_lt matches 8 run function nu:mech/step_l
execute if score @s nu_lt matches 17 run function nu:mech/step_r
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 18.. run scoreboard players set @s nu_lt 0''')
for k, q in (('l', 1), ('r', -1)):
    fn('mech/step_'+k, f'''{snd('step', 1.6, 1, '~ ~-20 ~')}
execute rotated ~ 0 positioned ^{q*2} ^{-SEAT-.6:.2f} ^2.5 run function nu:fx/debris
execute rotated ~ 0 run particle minecraft:dust_plume ^{q*2} ^-22 ^2.5 1.4 0.1 1.8 0.12 22 force
execute rotated ~ 0 run particle minecraft:campfire_cosy_smoke ^{q*2} ^-22 ^2.5 1.3 0.1 1.6 0.015 5 force
execute rotated ~ 0 positioned ^{q*2} ^{-SEAT+.5:.2f} ^1.5 run function nu:weapon/stomp''')
AIM = aim.Aim(globals()); AIM.install(False)      # mech/aim, mech/head, aim/mz_*, 각도별 자세

fn('fx/spark', '''particle minecraft:electric_spark ~ ~ ~ 0.4 0.4 0.4 1.2 30 force
particle minecraft:firework ~ ~ ~ 0.2 0.2 0.2 0.18 12 force
particle minecraft:smoke ~ ~ ~ 0.3 0.3 0.3 0.03 10 force''')
# ---------- 무장 ---------- (0 없음 1 사벨 2 라이플 3 바주카 4 판넬 5 발칸 6 방패 / 손에 든 것 hc: 1 라이플 2 바주카 3 사벨)
fn('mech/weapons', 'scoreboard players set #w nu_tmp 0\n'
 + '\n'.join(f'execute if items entity @a[tag=nu_me,limit=1] weapon.mainhand *[custom_data~{{nu:"{k}"}}] run scoreboard players set #w nu_tmp {n}' for n, k in enumerate([i[0] for i in ITEMS]+['shield'], 1))+'\n'
 + '\n'.join(f'execute if score @s nu_c{i} matches 1.. run scoreboard players remove @s nu_c{i} 1' for i in (1,2,3,4,5))+'''
scoreboard players operation @s nu_wpn = #w nu_tmp
function nu:mech/aim
execute if score @s nu_sp matches 1.. at @s run function nu:weapon/swap_tick
execute if score @s nu_sw matches 1.. at @s run function nu:weapon/swing
execute if score @s nu_rk matches 1.. run function nu:weapon/recoil
execute if score @s nu_sp matches 0 if score @s nu_sw matches 0 if score @s nu_rk matches 0 unless score @s nu_wpn = @s nu_us at @s run function nu:mech/anim_up
execute if score @s nu_ft matches 1.. at @s run function nu:weapon/funnel_tick
execute at @s run function nu:mech/left
scoreboard players set #fire nu_tmp 0
execute if entity @a[tag=nu_me,scores={ms_use=1..}] run scoreboard players set #fire nu_tmp 1
scoreboard players set @a[tag=nu_me] ms_use 0
execute if score #fire nu_tmp matches 1 if score @s nu_sp matches 0 if score @s nu_us = @s nu_wpn at @s run function nu:mech/fire
execute if score #p nu_tmp matches 1 run function nu:mech/hud
execute if score #p nu_tmp matches 1 at @s run function nu:mech/ambient''')
fn('mech/ambient', '''scoreboard players add @s nu_amb 1
execute if score @s nu_amb matches 64.. run scoreboard players set @s nu_amb 0
execute if score @s nu_amb matches 0 run playsound nu:cockpit player @a[tag=nu_me] ~ ~ ~ 0.35 1
execute unless score @s nu_us matches 1 run return 0
scoreboard players add @s nu_hm 1
execute if score @s nu_hm matches 40.. run scoreboard players set @s nu_hm 0
execute if score @s nu_hm matches 0 run playsound nu:saber_hum player @a ~ ~-5 ~ 0.5 1''')
READY = {0: 'stand', 1: 'saber', 2: 'rifle', 3: 'bazooka', 4: 'rifle', 5: 'stand', 6: 'stand'}; HC = {1: 'rifle', 2: 'bazooka', 3: 'saber'}
fn('mech/anim_up', '''scoreboard players set #tc nu_tmp 1
'''+''.join(f'execute if score @s nu_wpn matches {a} run scoreboard players set #tc nu_tmp {b}\n' for a, b in C['hold'].items())+'''execute unless score #tc nu_tmp = @s nu_hc run return run function nu:weapon/swap_start
scoreboard players operation @s nu_us = @s nu_wpn
'''+'\n'.join(f'execute if score @s nu_us matches {k} run function nu:set/r_{v}' for k, v in READY.items())+'''
execute if score @s nu_us matches 1 run playsound nu:saber_on player @a ~ ~ ~ 1.5 1
execute unless score @s nu_us matches 1 run playsound nu:servo player @a ~ ~-3 ~ 0.6 1.1
playsound nu:ui player @a[tag=nu_me] ~ ~ ~ 0.5 1
function nu:pilot/screen''')
SCR = ['none']+[i[0] for i in ITEMS]+['none']
fn('pilot/screen', '\n'.join(f'execute if score @s nu_us matches {n} as @a[tag=nu_me,limit=1] if {HAS("weapon.offhand","shield")} run item replace entity @s weapon.offhand with {shield_item(k)}' for n, k in enumerate(SCR)))
# 무기 교체: 손을 등 뒤로 -> 수납 -> 다음 무기로 손 이동 -> 잡고 꺼내기
fn('weapon/swap_start', '''scoreboard players operation @s nu_tc = #tc nu_tmp
scoreboard players set @s nu_sp 21
scoreboard players set @s nu_us -1
playsound nu:servo player @a ~ ~-3 ~ 1 0.9''')
fn('weapon/swap_tick', 'scoreboard players remove @s nu_sp 1\n'
 + '\n'.join(f'execute if score @s nu_sp matches 20 if score @s nu_hc matches {k} run function nu:set/r_go_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 13 if score @s nu_hc matches {k} run function nu:set/r_put_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 12 if score @s nu_tc matches {k} run function nu:set/r_rce_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 5 if score @s nu_tc matches {k} run function nu:set/r_rch_{v}' for k, v in HC.items())+'''
execute if score @s nu_sp matches 13 run playsound nu:dock player @a ~ ~-3 ~ 1 1
execute if score @s nu_sp matches 5 run playsound nu:undock player @a ~ ~-3 ~ 1 1
execute if score @s nu_sp matches 5 run scoreboard players operation @s nu_hc = @s nu_tc
execute if score @s nu_sp matches 3 run scoreboard players set @s nu_sp 0''')
fn('weapon/recoil', '''scoreboard players remove @s nu_rk 1
execute if score @s nu_rk matches 0 run scoreboard players set @s nu_us -1''')
# 왼팔: 0 기본 1 판넬 지휘 2 방패 방어
SHOTS = '@e[type=#nu:shots,nbt=!{inGround:1b},distance=..%d]'
fn('mech/left', f'''execute if score @s nu_gd matches 1.. run scoreboard players remove @s nu_gd 1
scoreboard players set #near nu_tmp 0
execute if score #p nu_tmp matches 1 if score @s nu_ft matches 0 positioned ~ ~-10 ~ if entity {SHOTS % 18} run scoreboard players set #near nu_tmp 1
execute if score #near nu_tmp matches 1 run scoreboard players set @s nu_gd 20
scoreboard players set #g nu_tmp 0
'''+''.join(f'execute if score @s nu_us matches {k} run scoreboard players set #g nu_tmp 1\n' for k in C.get('raise', [4]))+''.join(f'execute if score @s nu_us matches {k} run scoreboard players set #g nu_tmp 3\n' for k in C.get('aimL', []))+f'''execute if score @s nu_gd matches 1.. run scoreboard players set #g nu_tmp 2
execute if score @s nu_us matches 6 run scoreboard players set #g nu_tmp 2
execute unless score #g nu_tmp = @s nu_lg run function nu:mech/left_set
execute if score #near nu_tmp matches 1 positioned ~ ~-10 ~ if entity {SHOTS % 12} run function nu:weapon/block''')
fn('mech/left_set', '''scoreboard players operation @s nu_lg = #g nu_tmp
execute if score @s nu_lg matches 0 run function nu:set/l_stand
execute if score @s nu_lg matches 1 run function nu:set/l_raise
execute if score @s nu_lg matches 2 run function nu:set/l_guard
execute if score @s nu_lg matches 3 run function nu:set/l_aim
execute if score @s nu_lg matches 2 run playsound nu:servo player @a ~ ~-5 ~ 1 1.2''')
fn('weapon/block', f'''execute as {SHOTS % 12} at @s run function nu:fx/spark
kill {SHOTS % 12}
function nu:set/l_guard_k
scoreboard players set @s nu_lg -1
playsound nu:shield_block player @a ~ ~-5 ~ 2 1''')
fn('mech/fire', '\n'.join(f'execute if score @s nu_wpn matches {i} if score @s nu_c{i} matches 0 run function nu:weapon/{i_[0]}' for i, i_ in enumerate(ITEMS, 1)))
hud = ''
for i, (n, _, ko, c) in enumerate(ITEMS, 1):
    rdy = '' if i not in C['cooldown'] else f'if score @s nu_c{i} matches 0 '
    hud += f'execute if score @s nu_wpn matches {i} {rdy}run title @a[tag=nu_me] actionbar {{"text":"{ko}  ■ 발사 가능","color":"{c}"}}\n'
    if i in C['cooldown']: hud += f'execute if score @s nu_wpn matches {i} if score @s nu_c{i} matches 1.. run title @a[tag=nu_me] actionbar {{"text":"{ko}  □ 충전 중","color":"gray"}}\n'
fn('mech/hud', '''scoreboard players add @s nu_hud 1
execute unless score @s nu_hud matches 4.. run return 0
scoreboard players set @s nu_hud 0
scoreboard players set #rescr nu_tmp 0
execute as @a[tag=nu_me,limit=1] run function nu:pilot/kit
execute if score #rescr nu_tmp matches 1 run function nu:pilot/screen
'''+hud+'execute if score @s nu_wpn matches 6 run title @a[tag=nu_me] actionbar {"text":"@SHIELD@  ■ 방어 태세","color":"white"}')
# 조준: 파일럿 시선 끝에 표적 마커를 둔다
fn('weapon/aim', '''kill @e[type=marker,tag=nu_aim]
scoreboard players set #n nu_tmp 100
execute as @a[tag=nu_me,limit=1] at @s anchored eyes positioned ^ ^ ^5 anchored feet run function nu:weapon/ray''')
fn('weapon/ray', '''scoreboard players remove #n nu_tmp 1
execute if score #n nu_tmp matches 1.. if block ~ ~ ~ #nu:soft unless entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..2] positioned ^ ^ ^1.5 run return run function nu:weapon/ray
execute at @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..2.5,sort=nearest,limit=1] run return run summon marker ~ ~0.9 ~ {Tags:[nu,nu_aim]}
summon marker ~ ~ ~ {Tags:[nu,nu_aim]}''')
def at_muzzle(part, p, cmd, **kw):      # 총구: 조준되는 부위는 시선 각도까지, 나머지는 몸 변형별 위치
    a = AIM.at(part, p, cmd, kw)
    if a: return a
    return '\n'.join(f'execute if score @s nu_ln matches {v} at @s rotated ~ 0 positioned {point(part, p, full(**kw, v=v))} {cmd}' for v in M.BODY)
CUR = 'scoreboard players operation #cur nu_id = @s nu_id\n'
fire = lambda kind: f'summon item_display run function nu:shot/init_{kind}'
ST = dict(id=M.MECH, h=22); DMN = lambda kind: stats.damage(ST, kind); DM = lambda kind: f'scoreboard players set #dm nu_tmp {DMN(kind)}\n'      # 이번에 쏘는 탄의 대미지
fn('weapon/rifle', CUR+DM('beam')+f'''scoreboard players set @s nu_c2 10
scoreboard players set @s nu_rk 2
function nu:weapon/aim
{at_muzzle('rifle', (0,.58,8.6), fire('beam'), r='rifle')}
{at_muzzle('rifle', (0,.58,8.6), 'run function nu:fx/muzzle', r='rifle')}
function nu:set/r_rifle_k
{snd('beam_rifle')}''')
fn('weapon/bazooka', CUR+DM('bz')+f'''scoreboard players set @s nu_c3 30
scoreboard players set @s nu_rk 4
function nu:weapon/aim
{at_muzzle('bazooka', (0,0,5.4), fire('rocket'), r='bazooka')}
{at_muzzle('bazooka', (0,0,-4.2), 'run function nu:fx/backblast', r='bazooka')}
{at_muzzle('bazooka', (0,0,5.6), 'run function nu:fx/cannon', r='bazooka')}
function nu:set/r_bazooka_k
{snd('bazooka')}''')
fn('weapon/vulcan', CUR+DM('vulcan')+f'''function nu:weapon/aim
{at_muzzle('head', (.63,21.6,1.3), fire('bullet'))}
{at_muzzle('head', (-.63,21.6,1.3), fire('bullet'))}
{at_muzzle('head', (0,21.6,1.6), 'run function nu:fx/vulcan')}
function nu:set/h_shake
scoreboard players set @s nu_hs -1
{snd('vulcan', 2)}''')
# 추가 장비 (equip.py): 9번 칸, 미사일은 등의 미사일 포드에서
def _eqwi(k, name, color, model): return 'minecraft:warped_fungus_on_a_stick[custom_data={nu_w:1b,nu:"%s"},item_model="nu:%s",custom_name={"text":"%s","color":"%s","italic":false},lore=[{"text":"우클릭: 공격","color":"gray","italic":false}],max_stack_size=1,unbreakable={},enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:unbreakable","minecraft:enchantments"]}]' % (k, model, name, color)
def _eqw(u, s_, kind, o):
    pts = [(q*x, 21.6, -2.0+dz) for q in (-1, 1) for x, dz in ((2.1, 0), (2.5, -.3))]
    return CUR+DM('missile')+'scoreboard players set @s nu_ec 30\nfunction nu:weapon/aim\n'+'\n'.join(at_muzzle('torso', p_, fire('rocket')) for p_ in pts)+'\n'+at_muzzle('torso', (0, 21.8, -2.0), 'run function nu:fx/cannon')+'\n'+snd('bazooka', .9, 1.35), 30
EQF, EQH = equip.unit(globals(), dict(id=M.MECH), _eqwi, _eqw)
fn('weapon/saber', '''scoreboard players set @s nu_c1 14
scoreboard players set @s nu_sw 10
scoreboard players add @s nu_cb 1
execute if score @s nu_cb matches 2.. run scoreboard players set @s nu_cb 0
execute if score @s nu_cb matches 0 run function nu:set/r_swing_a
execute if score @s nu_cb matches 1 run function nu:set/r_swing_c
playsound nu:saber_swing player @a ~ ~ ~ 2 1''')
fn('weapon/swing', '''scoreboard players remove @s nu_sw 1
execute if score @s nu_sw matches 6 if score @s nu_cb matches 0 run function nu:set/r_swing_b
execute if score @s nu_sw matches 6 if score @s nu_cb matches 1 run function nu:set/r_swing_d
execute if score @s nu_sw matches 4 run function nu:weapon/slash
execute if score @s nu_sw matches 0 run scoreboard players set @s nu_us -1''')
def dmg(sel, n): return f'''execute if entity @a[tag=nu_own] as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,{sel}] run damage @s {n} minecraft:player_attack by @a[tag=nu_own,limit=1]
execute unless entity @a[tag=nu_own] as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,{sel}] run damage @s {n} minecraft:generic'''
fn('owner', '''tag @a remove nu_own
execute as @a[tag=nu_pilot] if score @s nu_id = #cur nu_id run tag @s add nu_own''')
fn('weapon/slash', CUR+'''function nu:owner
'''+AIM.hit(-15, 9, 'run function nu:weapon/slash_hit'))
fn('weapon/slash_hit', dmg('distance=..11', DMN('melee'))+'''
particle minecraft:dust_color_transition{from_color:[1.0,0.85,0.95],to_color:[1.0,0.2,0.6],scale:3} ~ ~5 ~ 4 4 3 0 70 force
particle minecraft:electric_spark ~ ~3 ~ 4 3 3 0.4 25 force
execute if entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..11] run playsound nu:saber_hit player @a ~ ~ ~ 2 1
execute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..11] at @s run function nu:fx/spark''')
# 밟기: 걸을 때는 발밑, 착지할 때는 넓게. 아래쪽의 상대만 맞는다
for n_, r_, d_ in (('stomp', 3.2, DMN('stomp')), ('landing_hit', 7, DMN('land'))): fn('weapon/'+n_, 'scoreboard players operation #cur nu_id = @s nu_id\nfunction nu:owner\n'+dmg(f'distance=..{r_:.1f}', d_)+f'\nexecute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..{r_:.1f}] at @s run particle minecraft:crit ~ ~1 ~ 0.4 0.4 0.4 0.4 12 force')
fn('weapon/landing', f'execute positioned ~ ~{-SEAT+.5:.2f} ~ run function nu:weapon/landing_hit')
fn('weapon/funnel', '''scoreboard players set @s nu_c4 400
scoreboard players set @s nu_ft 280
playsound nu:funnel_launch player @a ~ ~ ~ 2 1''')
ft = 'scoreboard players remove @s nu_ft 1\nexecute if score @s nu_ft matches 279 run function nu:set/f_launch\n'
for n, t in enumerate(range(268, 40, -20)): ft += f"execute if score @s nu_ft matches {t} run function nu:set/f_orbit_{'ab'[n % 2]}\n"
ft += '''execute if score @s nu_ft matches 24 run function nu:set/f_launch
execute if score @s nu_ft matches 13 run function nu:set/f_stow
execute if score @s nu_ft matches 13 run playsound nu:servo player @a ~ ~ ~ 1.5 1.1
execute if score @s nu_ft matches 1 run playsound nu:dock player @a ~ ~-5 ~ 1.5 1.1
'''
ft += f'execute if score @s nu_ft matches 30.. positioned ~ ~-11 ~ if entity {SHOTS % 16} run function nu:weapon/barrier\n'
for n, t in enumerate(range(245, 34, -5)): ft += f'execute if score @s nu_ft matches {t} run function nu:weapon/funnel_fire{n%6}\n'
fn('weapon/funnel_tick', ft)
fn('weapon/barrier', f'''execute as {SHOTS % 16} at @s run particle minecraft:dust_color_transition{{from_color:[0.8,1.0,1.0],to_color:[0.1,0.6,1.0],scale:3}} ~ ~ ~ 0.8 0.8 0.8 0 25 force
kill {SHOTS % 16}
playsound nu:barrier player @a ~ ~ ~ 1.5 1''')
for i in range(6):
    pos = point(f'funnel{i}', C['funnel_tip'], full(o='orbit_a'))
    fn(f'weapon/funnel_fire{i}', CUR+DM('funnel')+f'''kill @e[type=marker,tag=nu_aim]
execute positioned ~ ~-14 ~ at @e[type=#nu:hostile,distance=..64,sort=nearest,limit=1] run summon marker ~ ~1 ~ {{Tags:[nu,nu_aim]}}
execute unless entity @e[type=marker,tag=nu_aim] run return 0
execute at @s rotated ~ 0 positioned {pos} {fire('beam')}
{snd('funnel_fire', 2)}
execute at @s rotated ~ 0 positioned {pos} run function nu:fx/muzzle''')

# ---------- 탄 ----------
def strans(p): m = meta[p]; return '{translation:%s,left_rotation:[0f,0f,0f,1f],scale:%s,right_rotation:[0f,0f,0f,1f]}' % (f(m['c']), f([m['s']]*3))
for kind, life in (('beam', 22), ('rocket', 50), ('bullet', 18)):
    fn(f'shot/init_{kind}', '''data merge entity @s {Tags:[nu,nu_shot,nu_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"nu:shot_%s"}},brightness:{sky:15,block:15},view_range:4f,teleport_duration:1,transformation:%s}
scoreboard players operation @s nu_id = #cur nu_id
scoreboard players operation @s nu_dm = #dm nu_tmp
scoreboard players set @s nu_life %d
tp @s ~ ~ ~
rotate @s facing entity @e[type=marker,tag=nu_aim,limit=1]''' % (kind, kind, strans('shot_'+kind), life))
fn('shot/tick', '''scoreboard players remove @s nu_life 1
execute if score @s nu_life matches ..0 run return run kill @s
scoreboard players operation #cur nu_id = @s nu_id
execute if entity @s[tag=nu_beam] run scoreboard players set #n nu_tmp 8
execute if entity @s[tag=nu_bullet] run scoreboard players set #n nu_tmp 7
execute if entity @s[tag=nu_rocket] run scoreboard players set #n nu_tmp 3
execute if entity @s[tag=nu_rocket] run particle minecraft:campfire_cosy_smoke ^ ^ ^-1.5 0.15 0.15 0.15 0.01 5 force
execute if entity @s[tag=nu_rocket] run particle minecraft:flame ^ ^ ^-1.2 0.1 0.1 0.1 0.02 4 force
function nu:shot/step''')
fn('shot/step', '''execute unless block ~ ~ ~ #nu:soft run return run function nu:shot/hit
execute positioned ~-1 ~-1 ~-1 if entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,dx=1,dy=1,dz=1] positioned ~1 ~1 ~1 run return run function nu:shot/hit
scoreboard players remove #n nu_tmp 1
execute if score #n nu_tmp matches 1.. positioned ^ ^ ^1 run return run function nu:shot/step
tp @s ^ ^ ^1''')
HD = ' with storage nu:tmp h'
fn('shot/hit', '''function nu:owner
execute store result storage nu:tmp h.d int 1 run scoreboard players get @s nu_dm
execute if entity @s[tag=nu_beam] run function nu:shot/hit_beam'''+HD+'''
execute if entity @s[tag=nu_rocket] run function nu:shot/hit_rocket'''+HD+'''
execute if entity @s[tag=nu_bullet] run function nu:shot/hit_bullet'''+HD+'''
kill @s''')
fn('shot/hit_beam', dmg('distance=..3.5', '$(d)')+'''
particle minecraft:flash{color:[1.0,0.75,0.9,1.0]} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:explosion ~ ~ ~ 0.6 0.6 0.6 0 3 force
particle minecraft:lava ~ ~ ~ 0.5 0.5 0.5 0 14 force
particle minecraft:dust_color_transition{from_color:[1.0,0.9,0.97],to_color:[1.0,0.2,0.6],scale:3} ~ ~ ~ 1 1 1 0 35 force
particle minecraft:campfire_cosy_smoke ~ ~ ~ 0.5 0.5 0.5 0.03 8 force
function nu:fx/spark
playsound nu:beam_hit player @a ~ ~ ~ 2 1''')
fn('shot/hit_bullet', dmg('distance=..2', '$(d)')+'\nparticle minecraft:electric_spark ~ ~ ~ 0.1 0.1 0.1 0.6 8 force\nparticle minecraft:smoke ~ ~ ~ 0.15 0.15 0.15 0.03 5 force\nparticle minecraft:dust_plume ~ ~ ~ 0.1 0.1 0.1 0.1 4 force')
fn('shot/hit_rocket', dmg('distance=..8', '$(d)')+'''
function nu:fx/explosion
execute if score #terrain nu_tmp matches 1 run summon minecraft:tnt ~ ~ ~ {fuse:0,explosion_power:6f}''')
# ---------- 이펙트 ----------
def fxmodel(kind, s0, s1, dur, life, glow='{sky:15,block:15}'):      # 커졌다 사라지는 발광 모델
    m = meta['fx_'+kind]; tr = lambda s: '{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:%s,right_rotation:[0f,0f,0f,1f]}' % f([m['s']*s]*3)
    fn(f'fx/{kind}_init', 'data merge entity @s {Tags:[nu,nu_fx,nu_fx_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"nu:fx_%s"}},brightness:%s,view_range:4f,transformation:%s}\nscoreboard players set @s nu_life %d\nrotate @s ~ ~' % (kind, kind, glow, tr(s0), life))
    fn(f'fx/{kind}_grow', 'data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (dur, tr(s1)))
    fn(f'fx/{kind}_fade', 'data merge entity @s {start_interpolation:0,interpolation_duration:2,transformation:%s}' % tr(.01))
    return f'execute if score @s nu_life matches {life-1} if entity @s[tag=nu_fx_{kind}] run function nu:fx/{kind}_grow\nexecute if score @s nu_life matches 3 if entity @s[tag=nu_fx_{kind}] run function nu:fx/{kind}_fade\n'
fn('fx/tick', 'scoreboard players remove @s nu_life 1\n'+fxmodel('flash', .5, 1.3, 1, 5)+fxmodel('fire', .8, 3.6, 4, 9)+'execute if score @s nu_life matches ..0 run kill @s')
fn('fx/muzzle', '''execute summon item_display run function nu:fx/flash_init
particle minecraft:dust_color_transition{from_color:[1.0,0.9,0.97],to_color:[1.0,0.25,0.65],scale:2.5} ~ ~ ~ 0.5 0.5 0.5 0 18 force
particle minecraft:electric_spark ~ ~ ~ 0.3 0.3 0.3 0.8 10 force''')
fn('fx/cannon', '''particle minecraft:flash{color:[1.0,0.85,0.6,1.0]} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:flame ~ ~ ~ 0.4 0.4 0.4 0.12 25 force
particle minecraft:large_smoke ~ ~ ~ 0.6 0.6 0.6 0.08 20 force''')
fn('fx/backblast', '''particle minecraft:flame ~ ~ ~ 0.3 0.3 0.6 0.15 20 force
particle minecraft:white_smoke ~ ~ ~ 0.6 0.6 1 0.18 40 force
particle minecraft:campfire_cosy_smoke ~ ~ ~ 0.6 0.6 1 0.06 14 force''')
fn('fx/vulcan', '''particle minecraft:small_flame ~ ~ ~ 0.5 0.1 0.1 0.04 8 force
particle minecraft:smoke ~ ~ ~ 0.5 0.1 0.1 0.03 4 force
particle minecraft:electric_spark ~ ~ ~ 0.5 0.1 0.1 0.3 3 force''')
fn('fx/explosion', '''execute summon item_display run function nu:fx/fire_init
particle minecraft:flash{color:[1.0,0.9,0.7,1.0]} ~ ~ ~ 0.5 0.5 0.5 0 2 force
particle minecraft:explosion_emitter ~ ~ ~ 1 1 1 0 2 force
particle minecraft:flame ~ ~ ~ 2 2 2 0.25 90 force
particle minecraft:lava ~ ~ ~ 1.5 1.5 1.5 0 40 force
particle minecraft:large_smoke ~ ~1 ~ 2.2 2.2 2.2 0.08 70 force
particle minecraft:campfire_signal_smoke ~ ~1.5 ~ 1.8 1.5 1.8 0.05 28 force
particle minecraft:dust_plume ~ ~ ~ 2.5 0.5 2.5 0.35 60 force
particle minecraft:gust ~ ~ ~ 1 0.3 1 0 4 force
execute positioned ~ ~-1 ~ unless block ~ ~ ~ #nu:soft run function nu:fx/debris
playsound nu:explosion player @a ~ ~ ~ 1 1''')
M.weapons(globals())      # 기체별 무장 덮어쓰기
if EQF:      # 추가 장비: 이미 만든 함수 끝에 덧붙인다 (기체별 무장 덮어쓰기 뒤)
    for n_, t_ in (('pilot/kit', EQKIT[M.MECH]), ('mech/fire', '\n'.join(EQF)), ('mech/hud', hp.lines('mech/hud_eq', '\n'.join(EQH)))):
        open(f"{dp}/data/{C['ns']}/function/{n_}.mcfunction", 'a', encoding='utf8', newline='\n').write(ns(t_)+'\n')
meta['_hide'] = M.hide_table(list(AIM.worlds())); json.dump(meta, open(metaf, 'w'))      # 조준 자세까지 넣은 조종석 숨김 범위 (pack.py 가 읽는다)
print('DP ok', M.MECH)
