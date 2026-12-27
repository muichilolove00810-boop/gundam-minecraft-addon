# 218기 공용 엔진 생성기 (크기 등급 하나 = 이름공간 하나). ν건담용 datapack.py 에서 갈라져 나왔다.
# blender -b --python ms_engine.py -- <메타 폴더> <데이터팩 폴더> <msa..msf>
import sys, os, re, glob, json, zlib, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['MECH'] = 'base'
import model as M, frame, mech_base, transform as TR, classes as CLX, aim, stats, board, hp, space, cine, drone, psycho, damage
metad, dp, CLS = sys.argv[sys.argv.index('--')+1:][:3]; dp = os.path.abspath(dp); K, SEAT, CC = CLX.info(metad, CLS); CLX.apply(M, CC); AB = (CC or {}).get('abilities') or {}; PS = 16/(23.4/16)      # K: 등급 배율, PS: 모델 1칸 배율
UN = [u for f in sorted(glob.glob(metad+'/[a-z]*.json'))+sorted(glob.glob(metad+'/_forms_*.json')) for u in json.load(open(f, encoding='utf8')).values() if u and u.get('cls') == CLS]
MATE = {}      # 모습이 바뀌는 변신: 원래 기체 <-> 형태 (units/forms.py)
for u in UN:
    if u.get('form_of'): b_ = next(q for q in UN if q['id'] == u['form_of']); MATE[u['id']] = (b_, u['back']); MATE[b_['id']] = (u, u['form'])
meta = {p: {'c': (0, 0, 0), 's': PS*(CC or {}).get('pscale', {}).get(p, 1)} for p in M.ORDER+['shot_beam', 'shot_rocket', 'shot_bullet', 'fx_flash', 'fx_fire']}
for u in UN: TR.register(u)      # 외부 팩의 변신
TALLU = next((u for u in UN if u.get('tall')), None); assert all(u['tall'] == TALLU['tall'] for u in UN if u.get('tall')); DRONE = any(drone.key(u) for u in UN)      # TALLU: 관절이 늘어나는 형태 (디스트로이 모드). 등급마다 한 가지 골격만
SPD, BST, DMG = AB.get('speed', 1), AB.get('boost', 1), AB.get('damage', 1)

C = dict(ns=CLS, code='HF', name='중기체', title='HEAVY FRAME', subtitle='', shield='방패', terrain='미사일', hold={}, recolor={})
def ns(s):      # 명령은 nu 이름으로 쓰고, 다른 기체는 이름공간만 바꿔 독립적으로 동작시킨다 (효과음은 공용)
    for a, b in (('@CODE@', 'code'), ('@SHIELD@', 'shield'), ('@SUB@', 'subtitle'), ('@TITLE@', 'title')): s = s.replace(a, C[b])
    s = s.replace('@FREE@', 'tag=!any_pilot').replace('@CD_', CD)
    if C['ns'] != 'nu':
        s = re.sub(r'(?<![\w.])(?<!playsound )nu(?!:misc/)(?=[:_,\]])', C['ns'], s)
        for a, b in C.get('recolor', {}).items(): s = s.replace(a, b)
    return s
def w(path, s):
    if path.startswith('nu/'): path = C['ns']+path[2:]
    p = f'{dp}/data/{path}'; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf8', newline='\n').write(ns(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False, indent=1)))
CD = 'with entity @s item.components."minecraft:custom_data"'      # 기체 번호표 (root 아이템의 custom_data)
def fn(name, s):
    s = hp.lines(name, aim.dedupe(s)); s = psycho.lines(name, s) if TALLU else s; s = cine.lines(name, space.lines(name, s)); s = drone.lines(name, s) if DRONE else s
    s = re.sub(r'@-(\d+)', lambda m: '%.1f' % (-int(m[1])*K), s)      # @-22 = 22m 기준 높이를 등급에 맞춘 값
    w(f'nu/function/{name}.mcfunction', '\n'.join(('$' if '$(' in l and l.strip()[0] != '$' else '')+l.strip() for l in s.strip().splitlines())+'\n')

def quat(R):
    K = np.array([[R[0,0]-R[1,1]-R[2,2],0,0,0],[R[0,1]+R[1,0],R[1,1]-R[0,0]-R[2,2],0,0],
                  [R[0,2]+R[2,0],R[1,2]+R[2,1],R[2,2]-R[0,0]-R[1,1],0],[R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1],R.trace()]])/3
    q = np.linalg.eigh(K)[1][:,-1]; return q*(1 if q[3] >= 0 else -1)
def snd(n, vol=1, pitch=1, at='~ ~ ~', who='@a'): return f'playsound nu:{n} player {who} {at} {vol} {pitch}'      # 거리는 sounds.json 의 attenuation_distance
f = lambda a: '['+','.join(f'{x:.4f}f' for x in a)+']'
def trans(part, W, k=1):
    R, t, hide = W[part]; m = meta[part]; piv = np.array(M.J[part][2], float)
    p = (R@piv+t)*K-[0,SEAT,0]; s = .001 if hide else m['s']*k*K
    return '{translation:%s,left_rotation:%s,scale:%s,right_rotation:[0f,0f,0f,1f]}' % (f(p), f(quat(R)), f([s]*3))
def full(l='stand', r='stand', s='stand', h='mid', o='stow', v=0, j='off'):
    p = {k: dict(q) for k, q in {**M.LEGS[l], **M.RIGHT[r], **M.LEFT[s], **M.HEAD[h], **M.FUN[o], **M.JET[j]}.items()}; p['_body'] = M.BODY[v]
    dy, lean = p['_body']; a, b = mech_base.WINGPOSE[v]; p['wingL'] = dict(r=(a, 0, b)); p['wingR'] = dict(r=(a, 0, -b))
    if lean:        # 몸을 숙여도 총구는 수평 유지
        if r.startswith('rifle'): x, y_, z = p['uarmR']['r']; p['uarmR']['r'] = (x-lean, y_, z)
        if r.startswith('bazooka') and 'r' in p['bazooka']: x, y_, z = p['bazooka']['r']; p['bazooka']['r'] = (x-lean, y_, z)
    return p
def point(part, p, pose):
    R, t, _ = M.world(pose)[part]; q = (R@np.array(p, float)+t)*K-[0,SEAT,0]; return '^%.2f ^%.2f ^%.2f' % tuple(q)

0 and w('../pack.mcmeta', {'pack': {'description': 'RX-93 ν Gundam / MSN-04 Sazabi - 탑승 / 전투', 'min_format': [121,0], 'max_format': 999}})
opt = lambda L: {'values': [{'id': x, 'required': False} for x in L]}
mc = lambda s: ['minecraft:'+x for x in s.split()]
w('nu/tags/block/soft.json', opt(['#minecraft:air', '#minecraft:replaceable', '#minecraft:flowers', 'minecraft:water']))
w('nu/tags/block/pass.json', opt(['#nu:soft', '#minecraft:leaves', '#minecraft:logs']))
w('nu/tags/entity_type/ignore.json', opt(mc('item experience_orb item_display block_display text_display interaction marker area_effect_cloud falling_block tnt item_frame glow_item_frame painting leash_knot arrow spectral_arrow trident snowball egg ender_pearl fireball small_fireball dragon_fireball wither_skull shulker_bullet llama_spit splash_potion lingering_potion experience_bottle eye_of_ender firework_rocket fishing_bobber lightning_bolt evoker_fangs wind_charge breeze_wind_charge ominous_item_spawner armor_stand minecart chest_minecart hopper_minecart furnace_minecart tnt_minecart spawner_minecart command_block_minecart end_crystal')+['#minecraft:boat']))
w('nu/tags/entity_type/hostile.json', opt(['#minecraft:undead', '#minecraft:raiders']+mc('creeper spider cave_spider enderman endermite silverfish slime magma_cube blaze ghast guardian elder_guardian shulker hoglin piglin_brute warden breeze creaking wither ender_dragon vex evoker vindicator pillager ravager witch illusioner')))
w('nu/tags/entity_type/shots.json', opt(['#minecraft:impact_projectiles']+mc('fireball small_fireball dragon_fireball wither_skull shulker_bullet llama_spit')))
for n, k in dict(f='forward', b='backward', l='left', r='right', j='jump', s='sprint').items():
    w(f'nu/predicate/{n}.json', {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:type_specific/player': {'input': {k: True}}}})

OBJ = 'jx c5 jt jn hm amb id f b l r j s a ls lt us sw ft wpn c1 c2 c3 c4 life tmp hud ln hs lg gd sp hc tc rk cb cr cl ch pa tf tt tb tn ap bd lm hp hx hr ct gm nt bk kc kf kb kl kr ku kd kx kn dw fl'.split()
fn('load', '\n'.join(f'scoreboard objectives add nu_{o} dummy' for o in OBJ)+'''

scoreboard players add #next nu_id 0
scoreboard players add #terrain nu_tmp 0
scoreboard objectives add ms_key dummy
scoreboard players set #4 nu_tmp 4
''')
fn('terrain_on', 'scoreboard players set #terrain nu_tmp 1\ntellraw @s {"text":"'+C['terrain']+' 지형 파괴: 켜짐","color":"red"}')
fn('terrain_off', 'scoreboard players set #terrain nu_tmp 0\ntellraw @s {"text":"'+C['terrain']+' 지형 파괴: 꺼짐","color":"green"}')

# ---------- 소환 / 제거 ----------
VER = 'nu_v%08x' % zlib.crc32(b''.join(open(os.path.dirname(os.path.abspath(__file__))+f, 'rb').read() for f in ('/kit.py', '/model.py', '/mech_base.py', '/transform.py', '/classes.py', '/ms_engine.py', '/aim.py', '/stats.py', '/board.py', '/hp.py', '/space.py', '/cine.py', '/drone.py', '/trigger.py', '/psycho.py', '/damage.py'))+json.dumps(UN, ensure_ascii=False, sort_keys=True).encode())      # 내용이 바뀌면 달라지는 표식
BASE = full('stand', 'stand')
W0 = M.world(BASE)
fn('tick', 'execute as @e[type=item_display,tag=nu_root,tag=!'+VER+'] at @s rotated ~ 0 run function nu:mech/upgrade '+CD+'''
execute as @e[type=item] if items entity @s contents *[custom_data~{nu_w:1b}] run kill @s
execute unless entity @e[type=item_display,tag=nu,limit=1] unless entity @a[tag=nu_pilot,limit=1] run return 0
execute as @e[type=interaction,tag=nu_seat] if data entity @s interaction at @s run function nu:pilot/board
execute as @a[tag=nu_pilot] run function nu:pilot/check
execute as @e[type=item_display,tag=nu_root] at @s run function nu:mech/tick
execute as @e[type=item_display,tag=nu_shot] at @s run function nu:shot/tick
execute as @e[type=item_display,tag=nu_fx] run function nu:fx/tick
kill @e[type=marker,tag=nu_aim]
kill @e[type=marker,tag=nu_mz]
'''+board.TICK)
def disp(u, p, void=False): return '{id:"minecraft:item_display",Tags:[nu,nu_part,nu_p_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"ms:%s"}},brightness:{sky:15,block:3},view_range:4f,teleport_duration:2,transformation:%s}' % (p, 'void' if void else u['id']+'/'+p.lower(), trans(p, W0))
fn('summon', '$execute at @s rotated ~ 0 positioned ^ ^ ^16 rotated ~180 0 positioned over motion_blocking_no_leaves run function nu:m/$(m)/spawn')
fn('spawn_init', 'scoreboard players operation @s nu_id = #next nu_id\n'+'\n'.join(f'scoreboard players set @s nu_{o} 0' for o in OBJ if o not in ('id', 'tmp', 'life'))+'''
scoreboard players set @s nu_hc 1
execute if entity @s[tag=nu_mel] run scoreboard players set @s nu_hc 3
rotate @s ~ 0
execute on passengers run rotate @s ~ 0
tag @s remove nu_new
execute at @s run function nu:mech/seat
function nu:paint/apply '''+CD)
fn('mech/mark', '$function nu:m/$(m)/mark')
# ---------- 도색: 기체마다 많이 쓰인 색 3가지(부위 1~3)를 칠한다. 새 기체는 회색. 그늘(밝기 10단계)은 원래 모델 그대로 ----------
PT = {}; PTPAL = {}
for f_ in glob.glob(metad+'/_paint_*.json'): d_ = json.load(open(f_, encoding='utf8')); PT.update(d_['models']); PTPAL.update(d_['pal'])
PMUL = [round(h*b*1000) for h in (1.12, 1.4) for b in (.82, .91, 1., 1.09, 1.18)]      # ms_export.py HEAD['l'/'d'] x BINS
assert PMUL[:5] == [round(1.12*b*1000) for b in (.82, .91, 1., 1.09, 1.18)]
GREY = [0xC3C6CB, 0x8C9299, 0xA9AEB5]
PDYE = [('white', '하얀색', 0xF0F0EE), ('light_gray', '회백색', 0xA8ACB2), ('gray', '회색', 0x5E636B), ('black', '검은색', 0x26282E), ('brown', '갈색', 0x7A5230), ('red', '빨간색', 0xC22F35), ('orange', '주황색', 0xE8792A), ('yellow', '노란색', 0xE9B52C),
        ('lime', '연두색', 0x7BC83A), ('green', '초록색', 0x4E6A34), ('cyan', '청록색', 0x1E969A), ('light_blue', '하늘색', 0x5AB4E6), ('blue', '파란색', 0x2B4C9B), ('purple', '보라색', 0x6E3FA6), ('magenta', '자홍색', 0xC850B4), ('pink', '분홍색', 0xE38FB0)]
PSLOT = ['주 색', '보조 색', '포인트 색']
def pslots(root):      # 칠할 팔레트 글자 3개: 뼈대(f)·관절(d)·은색(s)·검정(k)과 빛나는 색(대문자)은 빼고, 많이 쓰인 순서
    from collections import Counter
    c = Counter(e[0] for p, L in PT.get(root, {}).items() for e in L if isinstance(e, list) and len(e[0]) == 1 and e[0].islower() and e[0] not in 'fdsk')
    return [k for k, _ in c.most_common(3)]
def pfam(uid): return next((u.get('form_of') for u in UN if u['id'] == uid and u.get('form_of')), None) or uid
def ptok(e, S, rc=None):      # 색 하나: 칠하는 색이면 $(s<부위>m<밝기>), 아니면 원래 색
    if isinstance(e, list) and e[0] in S: return f'$(s{S.index(e[0])}m{e[1]})'
    t = e[2] if isinstance(e, list) else e; return str(rc(t) if rc else t)
def pt_fn(name, model, S, parts, light=None, rc=None):
    M_ = PT.get(model, {}); L_ = []
    for p in parts:
        if p not in M_: continue
        L_.append('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {%sitem:{components:{"minecraft:custom_model_data":{colors:[%s]}}}}' % (p, f'brightness:{{sky:15,block:{light}}},' if light is not None else '', ','.join(ptok(e, S, rc) for e in M_[p])))
    fn(name, '\n'.join(L_) or 'scoreboard players add #pn nu_tmp 0')
def pcode(p): code = MCI*30+_O.index(p); return ((code & 7) << 16 | (code >> 3 & 7) << 8 | code >> 6)-0x070707      # 표식: 아래 3비트(7)를 부품 번호로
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
fn('paint/calc', '''$execute unless data entity @s item.components."minecraft:custom_data".pc run function nu:m/$(m)/pco
'''+'\n'.join(f'scoreboard players set #{n} nu_tmp {n}' for n in (65536, 256, 1000, 255, 8))+'\n'+'\n'.join(f'''execute store result score #c nu_tmp run data get entity @s item.components."minecraft:custom_data".pc[{s}]
scoreboard players operation #r nu_tmp = #c nu_tmp
scoreboard players operation #r nu_tmp /= #65536 nu_tmp
scoreboard players operation #g nu_tmp = #c nu_tmp
scoreboard players operation #g nu_tmp /= #256 nu_tmp
scoreboard players operation #g nu_tmp %= #256 nu_tmp
scoreboard players operation #b nu_tmp = #c nu_tmp
scoreboard players operation #b nu_tmp %= #256 nu_tmp
'''+'\n'.join(f'scoreboard players set #m nu_tmp {m}\nfunction nu:paint/v\nexecute store result storage nu:pt v.s{s}m{j} int 1 run scoreboard players get #v nu_tmp' for j, m in enumerate(PMUL)) for s in range(3)))
fn('paint/apply', '$function nu:paint/calc {m:"$(m)"}\n$function nu:m/$(m)/pt with storage nu:pt v')      # 표식 없는 칠 (내릴 때, 모습이 바뀔 때)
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
fn('paint/try', '''execute as @e[type=item_display,tag=nu_root] if score @s nu_id = #id nu_id at @s run function nu:paint/use
tag @a remove nu_try''')
SAY = lambda s: '\n'.join(f'execute if score #ps nu_tmp matches {i} run title @a[tag=nu_try] actionbar [{{"text":"도색 부위: ","color":"gray"}},{{"text":"{n} ({i+1}/3)","color":"white"}}{s}]' for i, n in enumerate(PSLOT))
fn('paint/use', '''execute store result score #ps nu_tmp run data get entity @s item.components."minecraft:custom_data".ps
scoreboard players set #pk nu_tmp 0
execute as @a[tag=nu_try] if predicate {type:"minecraft:entity_properties",entity:"this",predicate:{flags:{is_sneaking:true}}} run scoreboard players set #pk nu_tmp 1
execute if score #pk nu_tmp matches 1 run return run function nu:paint/next
execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:glow_ink_sac run return run function nu:paint/orig '''+CD+'''
execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:clay_ball run return run function nu:paint/grey '''+CD+'\n'
    +'\n'.join(f'execute if items entity @a[tag=nu_try,limit=1] weapon.mainhand minecraft:{k}_dye run return run function nu:paint/dye {{c:{c},n:"{n}"}}' for k, n, c in PDYE))
fn('paint/next', '''scoreboard players add #ps nu_tmp 1
execute if score #ps nu_tmp matches 3.. run scoreboard players set #ps nu_tmp 0
execute store result entity @s item.components."minecraft:custom_data".ps int 1 run scoreboard players get #ps nu_tmp
playsound minecraft:ui.button.click player @a[tag=nu_try] ~ ~ ~ 0.6 1.4
'''+SAY(',{"text":"  (웅크리고 우클릭: 다음 부위)","color":"dark_gray"}'))
PDONE = lambda say: f'''execute as @a[tag=nu_try,gamemode=!creative] run item modify entity @s weapon.mainhand {{type:"minecraft:set_count",count:-1,add:true}}
playsound minecraft:item.dye.use player @a ~ ~ ~ 2 0.9
playsound minecraft:block.lava.extinguish player @a ~ ~ ~ 0.6 1.6
particle minecraft:cloud ~ ~@-11 ~ 3 6 3 0.02 30 force
title @a[tag=nu_try] actionbar {say}
function nu:paint/apply '''+CD
fn('paint/dye', '''data modify storage nu:pt d set value {}
$data modify storage nu:pt d merge value {c:$(c),n:"$(n)"}
execute store result storage nu:pt d.s int 1 run scoreboard players get #ps nu_tmp
function nu:paint/dye2 with storage nu:pt d''')
fn('paint/dye2', '$data modify entity @s item.components."minecraft:custom_data".pc[$(s)] set value $(c)\n'+PDONE('[{"text":"도색: ","color":"gray"},{"text":"$(n)","color":"white"}]'))
fn('paint/orig', '$function nu:m/$(m)/pco\n'+PDONE('{"text":"원작 도색으로 되돌렸습니다","color":"gold"}'))
fn('paint/grey', f'data modify entity @s item.components."minecraft:custom_data".pc set value [{",".join(map(str, GREY))}]\n'+PDONE('{"text":"도색을 벗겨 회색으로","color":"gray"}'))
big_ = lambda en: en if len(en) <= 12 else en.split()[0] if len(en.split()[0]) <= 14 else ''      # 큰 글씨는 화면 폭에 맞게 형식 번호만
fn('mech/title', '$execute on passengers if entity @s[type=player] run function nu:m/$(m)/title')
fn('mech/kit', '$execute on passengers if entity @s[type=player] run function nu:m/$(m)/kit')
fn('mech/seat', f'''execute positioned ~ ~-{SEAT} ~ run summon interaction ~ ~ ~ {{Tags:[nu,nu_seat,nu_newseat],width:{9*K:.1f}f,height:{SEAT+3*K:.1f}f,response:1b}}
scoreboard players operation @e[type=interaction,tag=nu_newseat] nu_id = @s nu_id
tag @e[type=interaction,tag=nu_newseat] remove nu_newseat''')
fn('mech/upgrade', f'''function nu:mech/remove
$execute positioned ~ ~{-SEAT} ~ run function nu:m/$(m)/spawn
tellraw @a[distance=..128] {{"text":"[MS] 기체를 새 버전으로 교체했습니다.","color":"gray"}}''')
fn('remove', 'execute as @e[type=item_display,tag=nu_root,sort=nearest,limit=1] at @s run function nu:mech/remove')
fn('mech/remove', '''tag @s add nu_dead
scoreboard players operation #id nu_id = @s nu_id
execute on passengers if entity @s[type=player] run ride @s dismount
execute as @a[tag=nu_pilot] if score @s nu_id = #id nu_id run function nu:pilot/leave
execute as @e[type=interaction,tag=nu_seat] if score @s nu_id = #id nu_id run kill @s
execute as @e[type=item_display,tag=ms_dkc] if score @s nu_id = #id nu_id run function ms:deck/kill
execute on passengers unless entity @s[type=player] run kill @s
kill @s''')

# ---------- 탑승 / 전용 장비 ----------
ITEMS = [(k,) for k in ('saber', 'rifle', 'bazooka', 'funnel', 'vulcan')]
def weapon_item(k, model, name, color): return 'minecraft:warped_fungus_on_a_stick[custom_data={nu_w:1b,nu:"%s"},item_model="nu:%s",custom_name={"text":"%s","color":"%s","italic":false},lore=[{"text":"우클릭: 공격","color":"gray","italic":false}],max_stack_size=1,unbreakable={},enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:unbreakable","minecraft:enchantments"]}]' % (k, model, name, color)
def shield_item(scr): return 'minecraft:paper[custom_data={nu_w:1b,nu:"shield"},item_model="nu:shield",equippable={slot:"offhand",camera_overlay:"nu:misc/display",equip_sound:"minecraft:intentionally_empty",swappable:false},custom_model_data={strings:["%s"]},custom_name={"text":"@SHIELD@","color":"white","italic":false},lore=[{"text":"날아오는 공격을 자동으로 막음","color":"gray","italic":false},{"text":"F: 방패 들어올리기","color":"gray","italic":false}],max_stack_size=1,enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:enchantments"]}]' % scr
HAS = lambda slot, k: 'items entity @s %s *[custom_data~{nu:"%s"}]' % (slot, k)
fn('pilot/board', '''tag @s remove nu_dark
scoreboard players operation #id nu_id = @s nu_id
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
function nu:mech/mark '''+CD+'''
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
scoreboard players set #tf nu_tmp 0
execute on vehicle if entity @s[tag=nu_xs] run scoreboard players set #tf nu_tmp 1
execute if score #tf nu_tmp matches 1 run function nu:inv/save6 with storage nu:tmp a
scoreboard players set #tf nu_tmp 0
execute on vehicle if entity @s[tag=nu_dcan] run scoreboard players set #tf nu_tmp 1
execute if score #tf nu_tmp matches 1 run function nu:inv/save7 with storage nu:tmp a
function nu:pilot/kit
effect give @s minecraft:resistance infinite 4 true
effect give @s minecraft:fire_resistance infinite 0 true
effect give @s minecraft:water_breathing infinite 0 true
effect give @s minecraft:invisibility infinite 0 true
attribute @s minecraft:camera_distance modifier remove nu:cockpit
attribute @s minecraft:camera_distance modifier add nu:cockpit 28 add_value
title @s times 5 50 10
execute on vehicle run function nu:mech/title '''+CD+'''
tellraw @s [{"text":"[조종] ","color":"gold"},{"text":"WASD 이동 · 스페이스 상승 · Ctrl 부스트 · 우클릭 공격 · 1~5 무기 전환 · F 방패 · Shift 하차 · F5 시점","color":"white"}]
playsound nu:boot player @a ~ ~ ~ 1 1
playsound nu:dock player @a ~ ~ ~ 1 0.9''')
# 원래 핫바 1~5번과 보조손을 저장했다가 내릴 때 되돌린다
slots = [(f's{i}', f'hotbar.{i}', 'Inventory[{Slot:%db}]' % i) for i in (0, 1, 2, 3, 4, 8)]+[('off', 'weapon.offhand', 'equipment.offhand')]
fn('inv/save', '$execute if data storage nu:inv p$(id).x run return 0\n$data modify storage nu:inv p$(id).x set value 1b\n'+'\n'.join(f'$data modify storage nu:inv p$(id).{k} set from entity @s {src}\n$data remove storage nu:inv p$(id).{k}.Slot' for k, _, src in slots)+'\n'+'\n'.join(f'item replace entity @s {sl} with minecraft:air' for _, sl, _ in slots))
fn('inv/load', '$execute unless data storage nu:inv p$(id).x run return 0\n'+'\n'.join(f'item replace entity @s {sl} with minecraft:air\n$execute if data storage nu:inv p$(id).{k} run function nu:inv/put {{id:$(id),k:"{k}",slot:"{sl}"}}' for k, sl, _ in slots)+'\n$data remove storage nu:inv p$(id)')
fn('inv/save6', '''$execute if data storage nu:inv p$(id).x6 run return 0
$data modify storage nu:inv p$(id).x6 set value 1b
$data modify storage nu:inv p$(id).s5 set from entity @s Inventory[{Slot:5b}]
$data remove storage nu:inv p$(id).s5.Slot
$data modify storage nu:inv p$(id).s6 set from entity @s Inventory[{Slot:6b}]
$data remove storage nu:inv p$(id).s6.Slot
item replace entity @s hotbar.5 with minecraft:air
item replace entity @s hotbar.6 with minecraft:air
tellraw @s [{"text":"[변신/합체] ","color":"light_purple"},{"text":"6번 칸(변신), 7번 칸(합체/분리)을 들고 우클릭하세요. 변신하면 비행·잠항 형태는 스페이스 상승, 아래를 보며 전진하면 하강합니다.","color":"white"}]''')
fn('inv/load6', '''$execute unless data storage nu:inv p$(id).x6 run return 0
item replace entity @s hotbar.5 with minecraft:air
item replace entity @s hotbar.6 with minecraft:air
$execute if data storage nu:inv p$(id).s5 run function nu:inv/put {id:$(id),k:"s5",slot:"hotbar.5"}
$execute if data storage nu:inv p$(id).s6 run function nu:inv/put {id:$(id),k:"s6",slot:"hotbar.6"}''')
fn('inv/save7', '''$execute if data storage nu:inv p$(id).x7 run return 0
$data modify storage nu:inv p$(id).x7 set value 1b
$data modify storage nu:inv p$(id).s7 set from entity @s Inventory[{Slot:7b}]
$data remove storage nu:inv p$(id).s7.Slot
item replace entity @s hotbar.7 with minecraft:air
tellraw @s [{"text":"[분리 유닛] ","color":"light_purple"},{"text":"분리한 뒤 방향키로 따로 조종합니다 (Page Up/Down 상승/하강, 오른쪽 Ctrl 발사). 모드가 없으면 8번 칸 아이템을 들고 WASD, 스페이스, Ctrl, 우클릭.","color":"white"}]''')
fn('inv/load7', '''$execute unless data storage nu:inv p$(id).x7 run return 0
item replace entity @s hotbar.7 with minecraft:air
$execute if data storage nu:inv p$(id).s7 run function nu:inv/put {id:$(id),k:"s7",slot:"hotbar.7"}''')
fn('inv/put', '''summon item_display ~ ~ ~ {Tags:[nu,nu_itmp]}
$data modify entity @e[type=item_display,tag=nu_itmp,limit=1] item set from storage nu:inv p$(id).$(k)
$item replace entity @s $(slot) from entity @e[type=item_display,tag=nu_itmp,limit=1] contents
kill @e[type=item_display,tag=nu_itmp]''')
fn('pilot/kit', 'execute on vehicle run function nu:mech/kit '+CD)      # 장비 지급은 기체별
for i_, (t_, x_) in enumerate(((21, 'boot0'), (16, 'boot1'), (11, 'boot2'), (6, 'boot3'), (1, 'display'))): BOOT_ = globals().get('BOOT_', '')+f'\nexecute if score @s nu_lm matches {t_} run item modify entity @s weapon.offhand {{type:"minecraft:set_components",components:{{"minecraft:equippable":{{slot:"offhand",camera_overlay:"nu:misc/{x_}",equip_sound:"minecraft:intentionally_empty",swappable:false}}}}}}'
fn('pilot/bootscr', 'scoreboard players remove @s nu_lm 1\nexecute unless items entity @s weapon.offhand *[custom_data~{nu:"shield"}] run return 0'+('\nexecute if entity @s[tag=nu_dark] run return 0' if TALLU else '')+BOOT_+('\nexecute if score @s nu_lm matches ..16 on vehicle if entity @s[tag=nu_ntd] run function nu:pilot/ntd' if TALLU else ''))      # 모니터 켜지는 연출
fn('pilot/check', '''execute if score @s nu_lm matches 1.. run function nu:pilot/bootscr
scoreboard players set @s nu_tmp 0
tag @s add nu_chk
execute on vehicle if entity @s[tag=nu_root] run scoreboard players set @a[tag=nu_chk] nu_tmp 1
tag @s remove nu_chk
execute if score @s nu_tmp matches 0 unless data entity @s {Health:0f} at @s run function nu:pilot/leave''')
fn('pilot/leave', 'tag @s remove nu_pilot\ntag @s remove any_pilot\nclear @s *[custom_data~{nu_w:1b}]\n'+'''
execute store result storage nu:tmp a.id int 1 run scoreboard players get @s nu_id
function nu:inv/load6 with storage nu:tmp a
function nu:inv/load7 with storage nu:tmp a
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
board.install(globals(), True); cine.install(globals())
K_ = K; damage.install(globals(), 'm/$(m)')
# ---------- 피격 반응 ----------
# 맞을 때마다 맞은 부위가 움찔한다 (탄이 맞은 자리 = 표식 ms_hitpt, 없으면 몸통). 짧은 시간에 최대 체력의 1/4 이상 맞으면 뒤로 쓰러졌다가 일어난다
#   변신 중, 디스트로이 같은 늘어난 몸(nu_nr), 함선은 반응하지 않는다. 쓰러져 있는 동안은 움직이지도 쏘지도 못한다
REACT_ = 'function nu:hit/react'
def _add(q, k, d):
    q = dict(q); q[k] = dict(q.get(k, {})); q[k]['r'] = tuple(a+b for a, b in zip(q[k].get('r', (0, 0, 0)), d)); return q
HG_ = {'head': ['head'], 'arml': ['uarmL', 'farmL', 'shield'], 'armr': ['uarmR', 'farmR', 'rifle', 'saber', 'blade'], 'legl': ['thighL', 'shinL', 'footL'], 'legr': ['thighR', 'shinR', 'footR'], 'torso': None}      # 함수 이름은 소문자만
def _flinch(q, g):
    if g == 'head': return _add(q, 'head', (-16, 14, 0))
    if g == 'torso': q = dict(q); dy, ln = q['_body']; q['_body'] = (dy, ln-7); return q
    k = g[-1].upper(); s = 1 if k == 'L' else -1
    if g.startswith('arm'): return _add(q, 'uarm'+k, (-28, 0, 18*s))
    return _add(_add(q, 'thigh'+k, (-12, 0, 0)), 'shin'+k, (16, 0, 0))
def _down(q):      # 뒤로 벌렁: 몸 전체를 허리 축으로 젖히고 땅까지 내린다, 팔은 벌린다
    q = dict(q); q['_body'] = (-9.6, -78); q = _add(_add(q, 'uarmL', (-30, 0, 40)), 'uarmR', (-30, 0, -40)); return _add(_add(q, 'thighL', (12, 0, 6)), 'thighR', (17, 0, -6))
BODYP_ = [p for p in M.ORDER if p != 'jet']
def _apply(W, ps, n): return '\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (p, n, trans(p, W)) for p in ps)
for _m, _rr in (('', 'stand'), ('_m', 'mstand')):
    _st = full(r=_rr)
    for _g, _ps in HG_.items(): fn(f'hit/{_g}{_m}', _apply(M.world(_flinch(_st, _g)), _ps or BODYP_, 2)+'\nscoreboard players set @s nu_fl 5')
    fn(f'hit/down{_m}', _apply(M.world(_down(_st)), BODYP_, 7)); fn(f'hit/rise{_m}', _apply(M.world(_st), BODYP_, 10))
_PT = (('head', 'head', (0, 21.0, .3), 2.4), ('arml', 'uarmL', (4.1, 16.5, 0), 2.4), ('arml', 'farmL', (4.4, 12.8, 0), 2.4), ('armr', 'uarmR', (-4.1, 16.5, 0), 2.4), ('armr', 'farmR', (-4.4, 12.8, 0), 2.4),
       ('legl', 'thighL', (1.8, 10.0, 0), 2.8), ('legl', 'shinL', (2.0, 5.0, 0), 2.8), ('legr', 'thighR', (-1.8, 10.0, 0), 2.8), ('legr', 'shinR', (-2.0, 5.0, 0), 2.8))
fn('hit/react', '''execute if score @s nu_tf matches 1.. run return 0
execute if entity @s[tag=nu_nr] run return 0
execute if score @s nu_dw matches 1.. run return 0
scoreboard players operation @s nu_kn += #dl nu_tmp
scoreboard players operation #q nu_tmp = @s nu_hx
scoreboard players set #4 nu_tmp 4
scoreboard players operation #q nu_tmp /= #4 nu_tmp
execute if score @s nu_kn >= #q nu_tmp run return run function nu:hit/fall
scoreboard players set #hg nu_tmp 0
'''+'\n'.join(f'execute if score #hg nu_tmp matches 0 rotated ~ 0 positioned {point(p, c, BASE)} if entity @e[type=marker,tag=ms_hitpt,distance=..{r*K:.1f}] run scoreboard players set #hg nu_tmp {list(HG_).index(g)+1}' for g, p, c, r in _PT)+'''
execute if score #hg nu_tmp matches 0 run scoreboard players set #hg nu_tmp 6
'''+'\n'.join(f'execute if score #hg nu_tmp matches {i+1} if entity @s[tag=!nu_mel] run function nu:hit/{g}\nexecute if score #hg nu_tmp matches {i+1} if entity @s[tag=nu_mel] run function nu:hit/{g}_m' for i, g in enumerate(HG_)))
fn('hit/fall', '''scoreboard players set @s nu_kn 0
scoreboard players set @s nu_dw 50
scoreboard players set @s nu_fl 0
execute if entity @s[tag=!nu_mel] run function nu:hit/down
execute if entity @s[tag=nu_mel] run function nu:hit/down_m
playsound minecraft:entity.iron_golem.damage player @a ~ ~ ~ 3 0.5
playsound nu:explosion player @a ~ ~@-22 ~ 2 0.6
title @a[tag=nu_me] actionbar {"text":"기체가 쓰러졌다!","color":"red"}''')
fn('hit/tick', '''execute if score @s nu_fl matches 1.. run scoreboard players remove @s nu_fl 1
execute if score @s nu_fl matches 1 run scoreboard players set @s nu_ln -1
execute if score @s nu_kn matches 1.. run function nu:hit/decay
execute if score @s nu_dw matches 1.. run function nu:hit/down_tick''')
fn('hit/decay', '''scoreboard players operation #q nu_tmp = @s nu_hx
scoreboard players set #400 nu_tmp 400
scoreboard players operation #q nu_tmp /= #400 nu_tmp
execute if score #q nu_tmp matches ..0 run scoreboard players set #q nu_tmp 1
scoreboard players operation @s nu_kn -= #q nu_tmp
execute if score @s nu_kn matches ..-1 run scoreboard players set @s nu_kn 0''')
fn('hit/down_tick', '''scoreboard players remove @s nu_dw 1
execute if score @s nu_dw matches 42 run particle minecraft:campfire_cosy_smoke ~ ~@-22 ~ 4 0.5 4 0.02 40 force
execute if score @s nu_dw matches 42 run particle minecraft:explosion ~ ~@-22 ~ 4 0.3 4 0 6 force
execute if score @s nu_dw matches 42 run playsound minecraft:block.anvil.land player @a ~ ~@-22 ~ 2 0.5
execute if score @s nu_dw matches 12 if entity @s[tag=!nu_mel] run function nu:hit/rise
execute if score @s nu_dw matches 12 if entity @s[tag=nu_mel] run function nu:hit/rise_m
execute if score @s nu_dw matches 12 run playsound nu:dock player @a ~ ~ ~ 2 0.7
execute if score @s nu_dw matches 0 run scoreboard players set @s nu_ln -1''')
hp.install(globals(), 'execute store result score @s nu_hx run data get entity @s item.components."minecraft:custom_data".hp 10')
import equip; EQKIT = {}; equip.install(globals())
fn('pilot/eject', board.EJECT(True, SEAT)+'''execute rotated ~ 0 positioned ^ ^ ^8 positioned over motion_blocking_no_leaves run tp @a[tag=nu_leaving] ~ ~ ~ ~180 0
function nu:paint/apply '''+CD+'''
execute on passengers if entity @s[tag=nu_part] run data modify entity @s brightness.block set value 3
scoreboard players set @s nu_cr 16
scoreboard players set @s nu_us -1
function nu:mech/seat''')
fn('pilot/eject_lift', '''function nu:paint/apply '''+CD+'''
execute on passengers if entity @s[tag=nu_part] run data modify entity @s brightness.block set value 3
scoreboard players set @s nu_cr 16
scoreboard players set @s nu_us -1
function nu:mech/seat
function nu:lift/start_down''')

# ---------- 포즈: pose/<몸 변형 0~2>/<이름>, set/<이름> 이 현재 변형을 골라 적용 ----------
LP = [p for p in M.ORDER if p[:-1] in ('thigh', 'shin', 'foot')]; FP = [f'funnel{i}' for i in range(6)]
RP = ['uarmR', 'farmR', 'rifle', 'saber', 'blade', 'bazooka']; SP = ['uarmL', 'farmL', 'shield']
TL = 'execute if entity @s[tag=nu_tall] run return run function nu:'; T_ = ''      # T_: 지금 만드는 골격 ('' 보통, 't' 늘어난 것)
def posefn(name, parts, kw, dur):
    for v in M.BODY:
        pose = full(**kw, v=v)
        if v == 1 and M.BODY[1][1]: pose['head'] = dict(r=(M.HEAD[kw.get('h', 'mid')]['head']['r'][0]-14, 0, 0))     # 전경 자세에서도 정면 응시
        W = M.world(pose)
        fn(f'pose/{T_}{v}/{name}', '\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (p, dur, trans(p, W)) for p in parts))
    g = 'execute if score @s nu_tf matches 1 run return run function nu:tf/stow\n' if name == 'f_stow' else '' if name[0] == 'f' else 'execute if score @s nu_tf matches 1.. run return 0\n'
    if T_: return fn(f'sett/{name}', '\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/t{v}/{name}' for v in M.BODY))
    fn(f'set/{name}', g+(TL+f'sett/{name}\n' if TALLU else '')+'\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/{v}/{name}' for v in M.BODY))
    if name.startswith('r_m') and name != 'r_mega' and name != 'r_mega_k':
        n = name[3:]; p = f"{dp}/data/{CLS}/function/set/r_{n}.mcfunction"; DISP.append((p, ns(f'execute if entity @s[tag=nu_mel] if score @s nu_hc matches 3 run return run function nu:set/{name}\n')))
DISP = []
RD = {'mega_k': 1, 'mmega_k': 1, 'midle': 28, 'marm_a': 20, 'marm_b': 20, 'rifle_k': 1, 'bazooka_k': 1, 'swing_a': 4, 'swing_b': 3, 'swing_c': 4, 'swing_d': 3, 'idle': 28, 'arm_a': 20, 'arm_b': 20}
def poses_():
    posefn('body', M.BODYPARTS, {}, 6)
    for k in M.LEGS: posefn('leg_'+k, LP, dict(l=k), {'walk': 10, 'clim': 8, 'crou': 6, 'fly_': 20}.get(k[:4], 7))
    for k in M.RIGHT: posefn('r_'+k, RP, dict(r=k), 1 if k in ('rch_saber', 'rch_rifle', 'rch_bazooka') else RD.get(k, 6))
    for k in ('rifle', 'bazooka', 'saber'): posefn(f'r_go_{k}', RP, dict(r='rch_'+k), 6); posefn(f'r_put_{k}', RP, dict(r='rce_'+k), 1)
    for k in M.LEFT: posefn('l_'+k, SP, dict(s=k), {'idle': 28, 'arm_a': 20, 'arm_b': 20, 'guard': 4, 'guard_k': 1}.get(k, 6))
    posefn('r_relax', RP, dict(r='stand'), 28); posefn('r_mrelax', RP, dict(r='mstand'), 28); posefn('l_relax', SP, dict(s='stand'), 28)
    for k in M.HEAD: posefn('h_'+k, ['head'], dict(h=k), 1 if k == 'shake' else 8)
    for k in M.FUN: posefn('f_'+k, FP, dict(o=k), {'stow': 12, 'launch': 9}.get(k, 20))

    for v in M.BODY:
        for k in M.JET: fn(f'pose/{T_}{v}/j_{k}', 'execute on passengers if entity @s[tag=nu_p_jet] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (1 if k == 'off' else 2, trans('jet', M.world(full(v=v, j=k)), M.JET[k]['jet'].get('k', 1))))
poses_()
for p, l in DISP: t = open(p, encoding='utf8').read(); open(p, 'w', encoding='utf8', newline='\n').write(l+t)
for k in M.JET: fn(f'set/j_{k}', ('' if k == 'off' else f'execute if score @s nu_tf matches 1.. run return run function nu:tf/j_{k}\n')+(TL+f'sett/j_{k}\n' if TALLU else '')+'\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/{v}/j_{k}' for v in M.BODY))
if TALLU:
    T_ = 't'
    with CLX.Tall(M, TALLU):
        poses_()
        for k in M.JET: fn(f'sett/j_{k}', '\n'.join(f'execute if score @s nu_ln matches {v} run function nu:pose/t{v}/j_{k}' for v in M.BODY))
    T_ = ''
# ---------- 변신 ---------- (tf: 0 인간형 1 변신 형태(또는 변신 중) 2 복귀 중 / tt: 남은 동작 시간 / tb: 현재 장면)
def tset(path, W, parts, dur): fn(path, '\n'.join('execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (p, dur, trans(p, W)) for p in parts))
def tpoint(k, part, p): R, t, _ = TR.world(TR.POSES[k]['main'])[part]; q = (R@np.array(p, float)+t)*K-[0, SEAT, 0]; return '^%.2f ^%.2f ^%.2f' % tuple(q)
BODYP = [p for p in M.ORDER if p not in FP+['jet', 'saber', 'blade']]; MELP = ['saber', 'blade']; ST, STM = full(), full(r='mstand'); TFW = {}; TFK = sorted({TR.TF[u['id']] for u in UN if u['id'] in TR.TF})
def tscene(k, n, pose, dur, mel=None, fwd=0):      # 장면 하나: 몸 + (격투기 상시 휴대 기체만) 격투기 + (분리 중이 아니면) 비행체
    W = TR.world(pose, fwd); WM = TR.world(mel, fwd); TFW.setdefault(k, []).extend((W, WM)); tset(f'tf/{k}/{n}', W, BODYP, dur); tset(f'tf/{k}/{n}_f', W, FP, dur); tset(f'tf/{k}/{n}_m', WM, MELP, dur); tset(f'tf/{k}/{n}_h', W, MELP, 1)
TD = {'main': 8, 'alt': 18, 'left': 8, 'right': 8}
for k in TFK:
    P_ = TR.POSES[k]; mel = lambda q: {**q, 'saber': dict(TR.MEL), 'blade': {}}; MM = mel(P_['main'])
    for i, t in enumerate(TR.T[:-1], 1):
        if k in TR.STAGES: q = TR.STAGES[k][i-1]; tscene(k, f's{i}', q, 6, mel(q) if t >= .5 else {**q, 'saber': STM['saber'], 'blade': STM['blade']})
        else: tscene(k, f's{i}', TR.stage(ST, P_['main'], t), 6, TR.stage(STM, MM, t))
    tscene(k, 's0', ST, 6, STM)
    for n, q in P_.items(): tscene(k, n, q, {'beast': 7, 'brute': 7, 'tank': 3}.get(k, TD[n]), mel(q))
    tscene(k, 'ram', P_['main'], 3, MM, 4)
    for j in ('a', 'b'): W = TR.world({**P_['main'], 'jet': {}}); fn(f'tf/{k}/j_{j}', 'execute on passengers if entity @s[tag=nu_p_jet] run data merge entity @s {start_interpolation:0,interpolation_duration:2,transformation:%s}' % trans('jet', W, M.JET[j]['jet'].get('k', 1)))
SCN = ['s0', 's1', 's2', 's3', 'main', 'alt', 'left', 'right', 'ram']
for n in SCN: fn(f'tf/{n}', '\n'.join(f"""execute if entity @s[tag=nu_tf_{k}] run function nu:tf/{k}/{n}
execute if entity @s[tag=nu_tf_{k},tag=nu_mel] run function nu:tf/{k}/{n}_m
execute if entity @s[tag=nu_tf_{k},tag=!nu_mel] run function nu:tf/{k}/{n}_h
execute if entity @s[tag=nu_tf_{k}] if score @s nu_ft matches 0 run function nu:tf/{k}/{n}_f""" for k in TFK))
fn('tf/stow', '\n'.join(f'execute if entity @s[tag=nu_tf_{k}] run function nu:tf/{k}/main_f' for k in TFK))
for j in ('a', 'b'): fn(f'tf/j_{j}', '\n'.join(f'execute if entity @s[tag=nu_tf_{k}] run function nu:tf/{k}/j_{j}' for k in TFK))
fn('tf/rest', 'scoreboard players set @s nu_tb 0\nscoreboard players set @s nu_lt 0\nfunction nu:tf/main')
fn('tf/start', """scoreboard players set @s nu_tt 25
scoreboard players set @s nu_lt 0
scoreboard players set @s nu_sw 0
scoreboard players set @s nu_rk 0
scoreboard players set @s nu_jt 0
function nu:set/j_off"""+cine.START(40)+"""
execute if score @s nu_tf matches 0 run return run scoreboard players set @s nu_tf 1
scoreboard players set @s nu_tf 2""")
fn('tf/tick', """execute if score @s nu_tt matches 1.. run return run function nu:tf/morph
function nu:tf/cruise""")
STEPS = ((24, 1), (18, 2), (12, 3), (6, 4))
fn('tf/morph', 'scoreboard players remove @s nu_tt 1\n'
 + '\n'.join(f"execute if score @s nu_tf matches 1 if score @s nu_tt matches {t} run function nu:tf/{['', 's1', 's2', 's3', 'main'][i]}\nexecute if score @s nu_tf matches 2 if score @s nu_tt matches {t} run function nu:tf/{['', 's3', 's2', 's1', 's0'][i]}\nexecute if score @s nu_tt matches {t} run function nu:tf/fx{i}" for t, i in STEPS)+"""
execute if score @s nu_tt matches 0 if score @s nu_tf matches 2 run return run function nu:tf/human
execute if score @s nu_tt matches 0 run function nu:tf/rest""")
fn('tf/human', '\n'.join(f'scoreboard players set @s nu_{o} {v}' for o, v in (('tf', 0), ('ln', -1), ('ls', -1), ('hs', -1), ('lg', -1), ('us', -1), ('cr', 8), ('lt', 0))))
GL = 'execute rotated ~ 0 positioned ^ ^@-{} ^{} run particle minecraft:{} ~ ~ ~ {} force'.format
fn('tf/fx1', snd('undock', 1.6, .8, '~ ~@-8 ~')+'\n'+snd('servo', 1.6, .7, '~ ~@-8 ~')+'\n'+GL(8, 0, 'white_smoke', '2.5 3 2.5 0.12 45')+'\n'+GL(10, 0, 'electric_spark', '2 4 2 0.6 25'))
fn('tf/fx2', snd('servo', 1.8, .95, '~ ~@-8 ~')+'\n'+GL(10, 1, 'electric_spark', '3 2 3 0.8 30')+'\n'+GL(12, 0, 'campfire_cosy_smoke', '2 2 2 0.04 14'))
fn('tf/fx3', snd('servo', 1.8, 1.2, '~ ~@-8 ~')+'\n'+snd('dock', 1.4, 1.2, '~ ~@-8 ~')+'\n'+GL(10, 2, 'electric_spark', '2 2 3 0.8 30'))
fn('tf/fx4', snd('dock', 2, .75, '~ ~@-8 ~')+'\n'+snd('jet_start', 1, 1.1, '~ ~@-8 ~')+'\n'+GL(9, 0, 'white_smoke', '4 1.5 4 0.2 70')+'\n'+GL(9, 0, 'firework', '2 1.5 2 0.2 20')+f"""
execute positioned ~ ~{-SEAT} ~ unless block ~ ~-1.2 ~ #nu:pass run function nu:fx/dust""")
# 변신 형태의 움직임
fn('tf/run', '\n'.join(f"""execute if entity @s[tag=nu_tf_{k}] {w} if score #sl nu_tmp matches 0 if score @s nu_s matches 1 run return run tp @s ^ ^ ^{a}
execute if entity @s[tag=nu_tf_{k}] {w} if score #sl nu_tmp matches 0 run return run tp @s ^ ^ ^{b}
execute if entity @s[tag=nu_tf_{k}] {w} run return run tp @s ^ ^ ^{b*.6:.2f}""".replace('  ', ' ') for k in TFK for w, (a, b) in (((f'if block ~ ~{-SEAT+8*K:.2f} ~ minecraft:water', TR.WATER), ('', TR.SPEED[k])) if k in TR.SWIM else (('', TR.SPEED[k]),))))
yy = lambda o: f'~{-SEAT+o:.2f}'
fn('tf/fly', f"""scoreboard players set @s nu_a 1
scoreboard players set @s nu_pa 1
function nu:mech/jet
execute if score @s nu_j matches 1 if block ~ ~3 ~ #nu:pass run return run tp @s ~ ~0.9 ~
execute unless block ~ {yy(.06)} ~ #nu:pass run return run tp @s ~ ~0.5 ~
execute if score @s nu_cl matches 1.. run return 0
execute if score @s nu_f matches 1 if entity @a[tag=nu_me,x_rotation=-90..-30] if block ~ ~3 ~ #nu:pass run return run tp @s ~ ~0.6 ~
execute if score @s nu_f matches 1 if entity @a[tag=nu_me,x_rotation=28..90] if block ~ {yy(-.4)} ~ #nu:pass if block ~ {yy(-1.0)} ~ #nu:pass run tp @s ~ ~-0.9 ~""")
fn('tf/cruise', """scoreboard players set #q nu_tmp 0
execute if score @s nu_f matches 1 run scoreboard players set #q nu_tmp 1
execute if score @s nu_b matches 1 run scoreboard players set #q nu_tmp 1
execute if score @s nu_l matches 1 run scoreboard players set #q nu_tmp 1
execute if score @s nu_r matches 1 run scoreboard players set #q nu_tmp 1
execute if score @s nu_sw matches 1.. run return 0
execute if entity @s[tag=nu_tfly] run function nu:tf/bank
execute if entity @s[tag=nu_troll] run function nu:tf/roll
execute if entity @s[tag=nu_tgal] run function nu:tf/gallop
execute if score @s nu_jt matches 1.. run function nu:mech/jet_tick""")
# 비행: 좌우로 기울기 (tb 0 수평 1 왼쪽 2 오른쪽), 수평일 때 위아래로 떠 있음
fn('tf/bank', """scoreboard players set #k nu_tmp 0
execute if score @s nu_l matches 1 unless score @s nu_r matches 1 run scoreboard players set #k nu_tmp 1
execute if score @s nu_r matches 1 unless score @s nu_l matches 1 run scoreboard players set #k nu_tmp 2
execute unless score #k nu_tmp = @s nu_tb run return run function nu:tf/bank_set
execute unless score @s nu_tb matches 0 run return 0
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 20 run function nu:tf/alt
execute if score @s nu_lt matches 40.. run function nu:tf/rest""")
fn('tf/bank_set', """scoreboard players operation @s nu_tb = #k nu_tmp
scoreboard players set @s nu_lt 0
execute if score @s nu_tb matches 0 run function nu:tf/main
execute if score @s nu_tb matches 1 run function nu:tf/left
execute if score @s nu_tb matches 2 run function nu:tf/right""")
# 전차: 궤도 진동과 흙먼지
fn('tf/roll', f"""execute if score #q nu_tmp matches 0 if score @s nu_tb matches 1 run return run function nu:tf/rest
execute if score #q nu_tmp matches 0 run return 0
scoreboard players set @s nu_tb 1
execute if score @s nu_s matches 1 run function nu:mech/jet
execute if score @s nu_lt matches 0 run function nu:tf/alt
execute if score @s nu_lt matches 3 run function nu:tf/left
execute if score @s nu_lt matches 6 run function nu:tf/main
execute if score @s nu_lt matches 9 run function nu:tf/right
execute if score @s nu_lt matches 0 run playsound nu:servo player @a ~ ~@-18 ~ 1.2 0.5
execute if score @s nu_lt matches 4 positioned ~ ~{-SEAT} ~ unless block ~ ~-1.2 ~ #nu:pass run function nu:fx/dust
execute if score @s nu_lt matches 4 run function nu:weapon/landing {CD}
execute if score @s nu_lt matches 8 positioned ~ ~{-SEAT-.6:.2f} ~ unless block ~ ~ ~ #nu:pass run function nu:fx/debris
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 12.. run scoreboard players set @s nu_lt 0""")
# 맹수: 네 발 달리기
fn('tf/gallop', """execute if score #q nu_tmp matches 0 if score @s nu_tb matches 1 run return run function nu:tf/rest
execute if score #q nu_tmp matches 0 run scoreboard players add @s nu_lt 1
execute if score #q nu_tmp matches 0 if score @s nu_lt matches 24 run function nu:tf/alt
execute if score #q nu_tmp matches 0 if score @s nu_lt matches 48.. run return run function nu:tf/rest
execute if score #q nu_tmp matches 0 run return 0
execute if score @s nu_tb matches 0 run scoreboard players set @s nu_lt 0
scoreboard players set @s nu_tb 1
execute if score @s nu_s matches 1 run function nu:mech/jet
execute if score @s nu_lt matches 0 run function nu:tf/left
execute if score @s nu_lt matches 8 run function nu:tf/right
execute if score @s nu_lt matches 7 run function nu:mech/step_l
execute if score @s nu_lt matches 15 run function nu:mech/step_r
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 16.. run scoreboard players set @s nu_lt 0""")
fn('tf/jetfx', '\n'.join(f'execute if entity @s[tag=nu_tf_{k}] rotated ~ 0 run particle minecraft:{n} {tpoint(k, "torso", (q*.8, 15.0, -4.5))} {a} force' for k in TFK for q in (-1, 1) for n, a in (('smoke', '0.25 0.25 0.4 0.05 3'), ('small_flame', '0.2 0.2 0.3 0.06 3'))))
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
function nu:hit/tick
scoreboard players operation #tf nu_tmp = @s nu_tf
execute if score @s nu_dw matches 1.. run scoreboard players set #tf nu_tmp 1
execute if entity @s[tag=nu_dk] at @s rotated ~ 0 run function nu:mech/deck with entity @s item.components."minecraft:custom_data"
function nu:mech/weapons
'''+('execute if entity @s[tag=nu_fm] if score @s nu_tt matches 1.. run function nu:form/tick '+CD+'\n' if MATE else '')+('execute if entity @s[tag=nu_ntd] run function nu:form/timer\nexecute if entity @s[tag=nu_blind] if score @s nu_ct matches ..0 if score @s nu_tt matches ..0 run function nu:form/blind\nexecute if score @s nu_bk matches 1.. run function nu:form/dark '+CD+'\n' if TALLU else '')+'''tag @a remove nu_me''')
fn('mech/deck', '$function nu:m/$(m)/deck')
fn('deck/at', '''scoreboard players set @s ms_dk 0
$execute if score #tf nu_tmp matches 1.. run return run tp @s ~ ~$(d) ~
$tp @s ^$(x) ^$(y) ^$(z) ~ 0''')
fn('mech/input', '\n'.join(f'execute store success score @s nu_{k} if entity @a[tag=nu_me,predicate=nu:{k}]' for k in 'fblrjs'))
fn('mech/steer', '''execute rotated as @a[tag=nu_me,limit=1] rotated ~ 0 positioned ^ ^ ^1 rotated as @s rotated ~ 0 positioned ^ ^ ^3 run rotate @s facing ~ ~ ~
execute at @s on passengers if entity @s[type=item_display] run rotate @s ~ 0''')
fn('mech/idle_seat', f'''scoreboard players operation #id nu_id = @s nu_id
execute as @e[type=interaction,tag=nu_seat,distance=..80] if score @s nu_id = #id nu_id run tp @s ~ ~-{SEAT} ~''')
STEP_ = AB.get('step', 7.4)*K      # 기체끼리 겹치면 서로 밀어낸다 (뒤가 막혔으면 안 밀림)
fn('mech/move', f'''execute if score @s nu_dw matches 1.. run return 0
execute at @s facing entity @e[type=item_display,tag=ms_any,distance=0.5..{5.6*K:.2f},sort=nearest,limit=1] feet rotated ~ 0 if block ^ ^{-SEAT+STEP_:.2f} ^-{3.2*K:.2f} #nu:pass run tp @s ^ ^ ^-0.25
execute if score @s nu_cl matches 1.. run scoreboard players remove @s nu_cl 1
execute if score @s nu_ch matches 1.. run scoreboard players remove @s nu_ch 1
scoreboard players set #sl nu_tmp 0
execute if score @s nu_f matches 1 at @s rotated ~ 0 run function nu:mech/go
scoreboard players set #sl nu_tmp 1
execute if score @s nu_b matches 1 at @s rotated ~180 0 run function nu:mech/go
execute if score @s nu_l matches 1 at @s rotated ~-90 0 run function nu:mech/go
execute if score @s nu_r matches 1 at @s rotated ~90 0 run function nu:mech/go''')
STEP = AB.get('step', 7.4)*K      # 넘어갈 수 있는 높이 = 22m 의 1/3
fn('mech/go', f'''execute unless block ^ ^{-SEAT+STEP:.2f} ^2.8 #nu:pass run return 0
execute unless block ^ ^{-SEAT+12*K:.2f} ^2.8 #nu:pass run return 0
scoreboard players set #h nu_tmp 0
'''+'\n'.join(f'execute unless block ^ ^{-SEAT+.3+k:.2f} ^2.8 #nu:pass run scoreboard players set #h nu_tmp {k+1}' for k in range(int(STEP)))+f'''
execute positioned ^ ^{-SEAT:.2f} ^{4.5*K:.2f} positioned ~{-3*K:.2f} ~ ~{-3*K:.2f} if entity @e[type=item_display,tag=ms_any,dx={6*K-1:.2f},dy={SEAT+10*K-1:.2f},dz={6*K-1:.2f}] run return 0
execute positioned ^ ^{-SEAT+1.5:.2f} ^{2.5*K:.2f} as @e[type=item_display,tag=ms_deb,distance=..{3.2*K:.2f}] positioned as @s run function ms:debris/kick
execute if score #h nu_tmp matches 1.. run return run function nu:mech/climb
execute if score @s nu_tf matches 1.. run return run function nu:tf/run
execute if score @s nu_s matches 1 if score #sl nu_tmp matches 0 run return run tp @s ^ ^ ^{1.15*BST:.2f}
execute if score @s nu_s matches 1 run return run tp @s ^ ^ ^{.85*BST:.2f}
execute if score #sl nu_tmp matches 0 run return run tp @s ^ ^ ^{.42*SPD:.2f}
tp @s ^ ^ ^{.32*SPD:.2f}''')
fn('mech/climb', '''scoreboard players set @s nu_cl 10
execute if score #h nu_tmp matches 2.. run scoreboard players set @s nu_ch 12
execute if score @s nu_s matches 1 run return run tp @s ^ ^1.2 ^0.3
tp @s ^ ^0.55 ^0.12''')
y = lambda o: f'~{-SEAT+o:.2f}'
space.install(globals())
fn('mech/vertical', f'''scoreboard players set @s nu_a 0
execute if score @s nu_tf matches 1 if score #p nu_tmp matches 1 if entity @s[tag=nu_tfly] run return run function nu:tf/fly
'''+('execute if score #p nu_tmp matches 1 run return run function nu:space/move\n' if (CC or {}).get('static') else '')+('' if AB.get('fly', True) else 'execute if score @s nu_j matches 1 run scoreboard players set @s nu_j 0\n')+f'''execute if score @s nu_j matches 1 if block ~ ~3 ~ #nu:pass run return run function nu:mech/rise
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
execute unless score @s nu_ls matches 2 run playsound nu:jet_start player @a ~ ~@-5 ~ 1 1
tp @s ~ ~0.8 ~
function nu:mech/jet''')
fn('mech/land', '''scoreboard players set @s nu_pa 0
scoreboard players set @s nu_cr 9
particle minecraft:dust_plume ~ ~@-22 ~ 3.5 0.2 3.5 0.25 90 force
particle minecraft:campfire_cosy_smoke ~ ~@-22 ~ 3.5 0.1 3.5 0.05 30 force
playsound nu:land player @a ~ ~@-20 ~ 1 1
function nu:weapon/landing '''+CD+'''
function nu:fx/impact''')
# 추진: 화염 모델 깜빡임 + 열기 + 바닥이 가까우면 흙먼지
fn('mech/jet', f'''execute if score @s nu_jt matches ..0 run {snd('jet_start', .8, 1.1, '~ ~@-5 ~')}
scoreboard players set @s nu_jt 3''')
ND = [point('torso', (q*.8, 16.0, -4.5), full()) for q in (-1, 1)]
fn('mech/jet_tick', '''scoreboard players remove @s nu_jt 1
execute if score @s nu_jt matches 0 run return run function nu:set/j_off
scoreboard players add @s nu_jn 1
execute if score @s nu_jn matches 24.. run scoreboard players set @s nu_jn 0
execute if score @s nu_jn matches 0 run '''+snd('jet_loop', 1, 1, '~ ~@-5 ~')+'''
scoreboard players operation #j nu_tmp = @s nu_jn
scoreboard players operation #j nu_tmp %= #4 nu_tmp
execute if score #j nu_tmp matches 0 run function nu:set/j_a
execute if score #j nu_tmp matches 2 run function nu:set/j_b
execute if score @s nu_tf matches 1.. run return run function nu:tf/jetfx
'''+'\n'.join(f'execute rotated ~ 0 run particle minecraft:smoke {p} 0.25 0.4 0.25 0.05 3 force\nexecute rotated ~ 0 run particle minecraft:small_flame {p} 0.2 0.3 0.2 0.06 3 force' for p in ND)+f'''
execute positioned ~ ~{-SEAT} ~ unless block ~ ~-1.2 ~ #nu:pass run function nu:fx/dust
execute positioned ~ ~{-SEAT} ~ if block ~ ~-1.2 ~ #nu:pass unless block ~ ~@-5 ~ #nu:pass run function nu:fx/dust''')
fn('fx/dust', '''particle minecraft:dust_plume ~ ~0.1 ~ 3 0.1 3 0.18 8 force
particle minecraft:campfire_cosy_smoke ~ ~0.2 ~ 3 0.1 3 0.03 2 force''')
# 발밑 블록 조각 (재질별 파편 이펙트)
DEB = 'grass_block dirt stone sand snow_block deepslate gravel terracotta netherrack end_stone oak_planks'.split()
fn('fx/debris', '\n'.join(f'execute if block ~ ~ ~ minecraft:{b} run return run particle minecraft:block{{block_state:"minecraft:{b}"}} ~ ~1.2 ~ 2 0.3 2 0.3 70 force' for b in DEB)+'\nparticle minecraft:block{block_state:"minecraft:stone"} ~ ~1.2 ~ 2 0.3 2 0.3 50 force')
fn('fx/impact', f'execute positioned ~ ~{-SEAT-.6:.2f} ~ run function nu:fx/debris\nexecute positioned ~ ~{-SEAT+.5:.2f} ~ run particle minecraft:gust ~ ~ ~ 2 0.1 2 0 5 force')
# 다리 상태: 0 서기 1 걷기 2 비행/부스트 3 넘어가기 4 웅크림 / 몸 변형: 0 기본 1 전경 2 웅크림
fn('mech/anim', 'execute if score @s nu_dw matches 1.. run return 0\nexecute if score @s nu_fl matches 2.. run return 0\n'+('execute if entity @s[tag=nu_stg] if score @s nu_tt matches 1.. run return 0\n' if TALLU else '')+'''execute if score @s nu_tf matches 1.. run return run function nu:tf/tick
execute if score @s nu_cr matches 1.. run scoreboard players remove @s nu_cr 1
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
execute if score @s nu_lt matches 1 run playsound nu:servo player @a ~ ~@-12 ~ 0.7 0.8
execute if score @s nu_lt matches 21 run playsound nu:servo player @a ~ ~@-12 ~ 0.7 0.9
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 40.. run scoreboard players set @s nu_lt 0''')
fn('mech/hover', '''scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 20 run function nu:set/leg_fly_b
execute if score @s nu_lt matches 40 run function nu:set/leg_fly
execute if score @s nu_lt matches 40.. run scoreboard players set @s nu_lt 0''')
fn('mech/climb_anim', '''execute if score @s nu_lt matches 0 run function nu:set/leg_climb_a
execute if score @s nu_lt matches 9 run function nu:set/leg_climb_b
execute if score @s nu_lt matches 0 run playsound nu:servo player @a ~ ~@-12 ~ 1 0.7
execute if score @s nu_lt matches 8 run function nu:mech/step_l
execute if score @s nu_lt matches 17 run function nu:mech/step_r
scoreboard players add @s nu_lt 1
execute if score @s nu_lt matches 18.. run scoreboard players set @s nu_lt 0''')
for k, q in (('l', 1), ('r', -1)):
    fn('mech/step_'+k, f'''{snd('step', 1.6, 1, '~ ~@-20 ~')}
execute rotated ~ 0 positioned ^{q*2} ^{-SEAT-.6:.2f} ^2.5 run function nu:fx/debris
execute rotated ~ 0 run particle minecraft:dust_plume ^{q*2} ^@-22 ^2.5 1.4 0.1 1.8 0.12 22 force
execute rotated ~ 0 run particle minecraft:campfire_cosy_smoke ^{q*2} ^@-22 ^2.5 1.3 0.1 1.6 0.015 5 force
execute rotated ~ 0 positioned ^{q*2} ^{-SEAT+.5:.2f} ^1.5 run function nu:weapon/stomp'''+' '+CD)
AIM = AIM0 = aim.Aim(globals()); AIM.install(True)      # mech/aim, mech/head, aim/mz_*, 각도별 자세
if TALLU:      # 늘어난 골격의 조준 자세와 총구
    def pre(p): q = f"{dp}/data/{CLS}/function/{p}.mcfunction"; t = open(q, encoding='utf8').read(); open(q, 'w', encoding='utf8', newline='\n').write(ns(TL+(p.replace('set/', 'sett/') if p[:4] == 'set/' else p.replace('mz_', 'tmz_'))+'\n')+t)
    def fnt(name, t):
        m = name.replace('pose/', 'pose/t', 1) if name.startswith('pose/') else name.replace('set/', 'sett/', 1) if name.startswith('set/') else name.replace('mz_', 'tmz_', 1) if name.startswith('aim/mz_') else None
        if m: fn(m, t.replace('nu:pose/', 'nu:pose/t'))
    with CLX.Tall(M, TALLU): AIMT = aim.Aim({**globals(), 'fn': fnt}); AIMT.install(False)
    [pre(p) for p in ('set/h_aim', 'set/l_aim', 'aim/mz_r', 'aim/mz_l', 'aim/mz_h', 'aim/mz_m')]

fn('fx/spark', '''particle minecraft:electric_spark ~ ~ ~ 0.4 0.4 0.4 1.2 30 force
particle minecraft:firework ~ ~ ~ 0.2 0.2 0.2 0.18 12 force
particle minecraft:smoke ~ ~ ~ 0.3 0.3 0.3 0.03 10 force''')
# ---------- 무장 ---------- (0 없음 1 사벨 2 라이플 3 바주카 4 판넬 5 발칸 6 방패 / 손에 든 것 hc: 1 라이플 2 바주카 3 사벨)
fn('mech/weapons', 'execute if score @s nu_dw matches 1.. run return 0\n'+('execute if entity @s[tag=nu_stg] if score @s nu_tt matches 1.. run return 0\n' if TALLU else '')+'scoreboard players set #w nu_tmp 0\n'
 + '\n'.join(f'execute if items entity @a[tag=nu_me,limit=1] weapon.mainhand *[custom_data~{{nu:"{k}"}}] run scoreboard players set #w nu_tmp {n}' for n, k in enumerate([i[0] for i in ITEMS]+['shield', 'form', 'combo', 'unit', 'field'], 1))+'\n'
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
execute if score #fire nu_tmp matches 1 if score @s nu_tt matches 0 if score @s nu_sp matches 0 if score @s nu_us = @s nu_wpn at @s run function nu:mech/fire '''+CD+'''
execute if score #p nu_tmp matches 1 run function nu:mech/hud
execute if score #p nu_tmp matches 1 at @s run function nu:mech/ambient''')
fn('mech/ambient', '''scoreboard players add @s nu_amb 1
execute if score @s nu_amb matches 64.. run scoreboard players set @s nu_amb 0
execute if score @s nu_amb matches 0 run playsound nu:cockpit player @a[tag=nu_me] ~ ~ ~ 0.35 1
execute unless score @s nu_us matches 1 run return 0
scoreboard players add @s nu_hm 1
execute if score @s nu_hm matches 40.. run scoreboard players set @s nu_hm 0
execute if score @s nu_hm matches 0 run playsound nu:saber_hum player @a ~ ~@-5 ~ 0.5 1''')
READY = {0: 'stand', 1: 'saber', 2: 'rifle', 3: 'bazooka', 4: 'rifle', 5: 'stand', 6: 'stand', 7: 'stand', 8: 'stand', 9: 'stand', 10: 'stand'}; HC = {1: 'rifle', 2: 'bazooka', 3: 'saber'}
fn('mech/anim_up', '''scoreboard players set #tc nu_tmp 1
execute if entity @s[tag=nu_mel] run scoreboard players set #tc nu_tmp 3
execute if score @s nu_wpn matches 2 if entity @s[tag=nu_gun] run scoreboard players set #tc nu_tmp 1
execute if score @s nu_wpn matches 1 run scoreboard players set #tc nu_tmp 3
execute if score @s nu_wpn matches 3 if entity @s[tag=nu_bz] run scoreboard players set #tc nu_tmp 2
execute unless score #tc nu_tmp = @s nu_hc run return run function nu:weapon/swap_start
scoreboard players operation @s nu_us = @s nu_wpn
'''+'\n'.join(f'execute if score @s nu_us matches {k} run function nu:set/r_{v}' for k, v in READY.items())+'''
execute if score @s nu_us matches 3 unless entity @s[tag=nu_bz] run function nu:set/r_mega
'''+'\n'.join(f'execute if score @s nu_us matches {k} if entity @s[tag=nu_r{k}] run function nu:set/r_rifle' for k in (3, 5))+'''
execute if score @s nu_us matches 1 run playsound nu:saber_on player @a ~ ~ ~ 1.5 1
execute unless score @s nu_us matches 1 run playsound nu:servo player @a ~ ~@-3 ~ 0.6 1.1
playsound nu:ui player @a[tag=nu_me] ~ ~ ~ 0.5 1
function nu:pilot/screen''')
fn('pilot/screen', 'function nu:mech/screen '+CD)
if TALLU: fn('pilot/ntd', 'execute on passengers if entity @s[type=player] if score @s nu_lm matches ..1 run execute on vehicle run function nu:pilot/screen_all\nexecute on passengers if entity @s[type=player] if score @s nu_lm matches 2.. run item modify entity @s weapon.offhand {type:"minecraft:set_components",components:{"minecraft:equippable":{slot:"offhand",camera_overlay:"nu:misc/ntd_full",equip_sound:"minecraft:intentionally_empty",swappable:false}}}')
SCR = ['none', 'saber', 'rifle', 'bazooka', 'funnel', 'vulcan', 'none', 'none', 'none', 'none']
fn('mech/screen', ('execute if entity @s[tag=nu_ntd] as @a[tag=nu_me,limit=1] if '+HAS('weapon.offhand', 'shield')+' run return run function nu:m/$(m)/scr_ntd\n' if TALLU else '')+'\n'.join(f'$execute if score @s nu_us matches {n} as @a[tag=nu_me,limit=1] if {HAS("weapon.offhand","shield")} run function nu:m/$(m)/scr_{k}' for n, k in enumerate(SCR)))
# 무기 교체: 손을 등 뒤로 -> 수납 -> 다음 무기로 손 이동 -> 잡고 꺼내기
fn('weapon/swap_start', '''scoreboard players operation @s nu_tc = #tc nu_tmp
scoreboard players set @s nu_sp 21
scoreboard players set @s nu_us -1
playsound nu:servo player @a ~ ~@-3 ~ 1 0.9''')
fn('weapon/swap_tick', 'scoreboard players remove @s nu_sp 1\n'
 + '\n'.join(f'execute if score @s nu_sp matches 20 if score @s nu_hc matches {k} run function nu:set/r_go_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 13 if score @s nu_hc matches {k} run function nu:set/r_put_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 12 if score @s nu_tc matches {k} run function nu:set/r_rce_{v}' for k, v in HC.items())+'\n'
 + '\n'.join(f'execute if score @s nu_sp matches 5 if score @s nu_tc matches {k} run function nu:set/r_rch_{v}' for k, v in HC.items())+'''
execute if score @s nu_sp matches 13 run playsound nu:dock player @a ~ ~@-3 ~ 1 1
execute if score @s nu_sp matches 5 run playsound nu:undock player @a ~ ~@-3 ~ 1 1
execute if score @s nu_sp matches 5 run scoreboard players operation @s nu_hc = @s nu_tc
execute if score @s nu_sp matches 3 run scoreboard players set @s nu_sp 0''')
fn('weapon/recoil', '''scoreboard players remove @s nu_rk 1
execute if score @s nu_rk matches 0 run scoreboard players set @s nu_us -1''')
# 왼팔: 0 기본 1 판넬 지휘 2 방패 방어
SHOTS = '@e[type=#nu:shots,nbt=!{inGround:1b},distance=..%d]'
fn('mech/left', f'''execute if score @s nu_gd matches 1.. run scoreboard players remove @s nu_gd 1
scoreboard players set #near nu_tmp 0
execute if score #p nu_tmp matches 1 if score @s nu_ft matches 0 positioned ~ ~@-10 ~ if entity {SHOTS % 18} run scoreboard players set #near nu_tmp 1
execute if score #near nu_tmp matches 1 run scoreboard players set @s nu_gd 20
scoreboard players set #g nu_tmp 0
'''+''.join(f'execute if score @s nu_us matches {k} run scoreboard players set #g nu_tmp 1\n' for k in C.get('raise', [4]))+''.join(f'execute if score @s nu_us matches {k} if entity @s[tag=nu_l{k}] run scoreboard players set #g nu_tmp 3\n' for k in (2, 3, 4, 5))+f'''execute if score @s nu_gd matches 1.. run scoreboard players set #g nu_tmp 2
execute if score @s nu_us matches 6 run scoreboard players set #g nu_tmp 2
execute unless score #g nu_tmp = @s nu_lg run function nu:mech/left_set
execute if score #near nu_tmp matches 1 positioned ~ ~@-10 ~ if entity {SHOTS % 12} run function nu:weapon/block''')
fn('mech/left_set', '''scoreboard players operation @s nu_lg = #g nu_tmp
execute if score @s nu_lg matches 0 run function nu:set/l_stand
execute if score @s nu_lg matches 1 run function nu:set/l_raise
execute if score @s nu_lg matches 2 run function nu:set/l_guard
execute if score @s nu_lg matches 3 run function nu:set/l_aim
execute if score @s nu_lg matches 2 run playsound nu:servo player @a ~ ~@-5 ~ 1 1.2''')
fn('weapon/block', f'''execute as {SHOTS % 12} at @s run function nu:fx/spark
kill {SHOTS % 12}
function nu:set/l_guard_k
scoreboard players set @s nu_lg -1
playsound nu:shield_block player @a ~ ~@-5 ~ 2 1''')
fn('mech/fire', '$function nu:m/$(m)/fire'); fn('mech/hudt', '$function nu:m/$(m)/hud')
fn('mech/hud', '''scoreboard players add @s nu_hud 1
execute unless score @s nu_hud matches 4.. run return 0
scoreboard players set @s nu_hud 0
'''+('''execute if score @s nu_bk matches 1.. run return 0
scoreboard players set #20 nu_tmp 20
scoreboard players operation #nt nu_tmp = @s nu_nt
scoreboard players operation #nt nu_tmp /= #20 nu_tmp
''' if TALLU else '')+'''scoreboard players set #rescr nu_tmp 0
execute as @a[tag=nu_me,limit=1] run function nu:pilot/kit
execute if score #rescr nu_tmp matches 1 run function nu:pilot/screen
function nu:mech/hudt '''+CD)
# 조준: 파일럿 시선 끝에 표적 마커를 둔다
fn('weapon/aim', '''kill @e[type=marker,tag=nu_aim]
scoreboard players set #n nu_tmp 100
execute as @a[tag=nu_me,limit=1] at @s anchored eyes positioned ^ ^ ^5 anchored feet run function nu:weapon/ray''')
fn('weapon/ray', '''scoreboard players remove #n nu_tmp 1
execute if score #n nu_tmp matches 1.. if block ~ ~ ~ #nu:soft unless entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..2] positioned ^ ^ ^1.5 run return run function nu:weapon/ray
execute at @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..2.5,sort=nearest,limit=1] run return run summon marker ~ ~0.9 ~ {Tags:[nu,nu_aim]}
summon marker ~ ~ ~ {Tags:[nu,nu_aim]}''')
TALLNOW = False
def at_muzzle(part, p, cmd, **kw):      # 총구: 조준되는 부위는 시선 각도까지, 나머지는 몸 변형별 위치
    a = (AIMT if TALLNOW else AIM).at(part, p, cmd, kw)
    if a: return a
    return '\n'.join(f'execute if score @s nu_ln matches {v} at @s rotated ~ 0 positioned {point(part, p, full(**kw, v=v))} {cmd}' for v in M.BODY)
SC = ' with storage nu:tmp sc'
CUR = 'scoreboard players operation #cur nu_id = @s nu_id\ndata modify storage nu:tmp sc set from entity @s item.components."minecraft:custom_data"\n'
fire = lambda kind: f'summon item_display run function nu:shot/init_{kind}'+SC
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
execute if score @s nu_tf matches 1 if score @s nu_tt matches 0 if score @s nu_sw matches 7 run function nu:tf/ram
execute if score @s nu_tf matches 1 if score @s nu_tt matches 0 if score @s nu_sw matches 3 run function nu:tf/rest
execute if score @s nu_sw matches 4 run function nu:weapon/slash
execute if score @s nu_sw matches 0 run scoreboard players set @s nu_us -1''')
def dmg(sel, n): return f'''execute if entity @a[tag=nu_own] as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,{sel}] run damage @s {n} minecraft:player_attack by @a[tag=nu_own,limit=1]
execute unless entity @a[tag=nu_own] as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,{sel}] run damage @s {n} minecraft:generic'''
fn('owner', '''tag @a remove nu_own
execute as @a[tag=nu_pilot] if score @s nu_id = #cur nu_id run tag @s add nu_own''')
fn('weapon/slash', CUR+'''function nu:owner
execute if score @s nu_tf matches 1.. rotated ~ 0 positioned ^ ^@-15 ^'''+f'{9*K:.1f}'+''' run return run function nu:weapon/slash_hit'''+SC+'\n'+AIM.hit(-15*K, 9*K, 'run function nu:weapon/slash_hit'+SC))
fn('weapon/slash_hit', dmg('distance=..11', '$(dm)')+'''
particle minecraft:dust_color_transition{from_color:$(ca),to_color:$(cb),scale:3} ~ ~5 ~ 4 4 3 0 70 force
particle minecraft:electric_spark ~ ~3 ~ 4 3 3 0.4 25 force
execute if entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..11] run playsound nu:saber_hit player @a ~ ~ ~ 2 1
execute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..11] at @s run function nu:fx/spark''')
# 밟기: 걸을 때는 발밑, 착지할 때는 넓게. 아래쪽의 상대만 맞는다
for n_, r_, d_ in (('stomp', 3.2, '$(ds)'), ('landing_hit', 7, '$(dl)')): fn('weapon/'+n_, 'scoreboard players operation #cur nu_id = @s nu_id\nfunction nu:owner\n'+dmg(f'distance=..{r_*K:.1f}', d_)+f'\nexecute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..{r_*K:.1f}] at @s run particle minecraft:crit ~ ~1 ~ 0.4 0.4 0.4 0.4 12 force')
fn('weapon/landing', f'$execute positioned ~ ~{-SEAT+.5:.2f} ~ run function nu:weapon/landing_hit {{dl:$(dl)}}')
fn('weapon/funnel', '''scoreboard players set @s nu_c4 400
scoreboard players set @s nu_ft 280
playsound nu:funnel_launch player @a ~ ~ ~ 2 1''')
ft = 'scoreboard players remove @s nu_ft 1\nexecute if score @s nu_ft matches 279 run function nu:set/f_launch\n'
for n, t in enumerate(range(268, 40, -20)): ft += f"execute if score @s nu_ft matches {t} run function nu:set/f_orbit_{'ab'[n % 2]}\n"
ft += '''execute if score @s nu_ft matches 24 run function nu:set/f_launch
execute if score @s nu_ft matches 13 run function nu:set/f_stow
execute if score @s nu_ft matches 13 run playsound nu:servo player @a ~ ~ ~ 1.5 1.1
execute if score @s nu_ft matches 1 run playsound nu:dock player @a ~ ~@-5 ~ 1.5 1.1
'''
ft += f'execute if score @s nu_ft matches 30.. positioned ~ ~@-11 ~ if entity {SHOTS % 16} run function nu:weapon/barrier\n'
for n, t in enumerate(range(245, 34, -5)): ft += f'execute if score @s nu_ft matches {t} run function nu:weapon/funnel_fire{n%6}\n'
fn('weapon/funnel_tick', ft)
fn('weapon/barrier', f'''execute as {SHOTS % 16} at @s run particle minecraft:dust_color_transition{{from_color:[0.8,1.0,1.0],to_color:[0.1,0.6,1.0],scale:3}} ~ ~ ~ 0.8 0.8 0.8 0 25 force
kill {SHOTS % 16}
playsound nu:barrier player @a ~ ~ ~ 1.5 1''')
for i in range(6):
    pos = point(f'funnel{i}', (0, 3, 0), full(o='orbit_a'))
    fn(f'weapon/funnel_fire{i}', CUR+f'''data modify storage nu:tmp sc.d set from storage nu:tmp sc.df
kill @e[type=marker,tag=nu_aim]
execute positioned ~ ~@-14 ~ at @e[type=#nu:hostile,distance=..64,sort=nearest,limit=1] run summon marker ~ ~1 ~ {{Tags:[nu,nu_aim]}}
execute unless entity @e[type=marker,tag=nu_aim] run return 0
execute at @s rotated ~ 0 positioned {pos} {fire('beam')}
{snd('funnel_fire', 2)}
execute at @s rotated ~ 0 positioned {pos} run function nu:fx/muzzle{SC}''')

# ---------- 탄 ----------
def strans(p): m = {'c': (0, 0, 0), 's': PS*K}; return '{translation:%s,left_rotation:[0f,0f,0f,1f],scale:%s,right_rotation:[0f,0f,0f,1f]}' % (f(m['c']), f([m['s']]*3))
for kind, life in (('beam', 22), ('rocket', 50), ('bullet', 18)):
    fn(f'shot/init_{kind}', '''data merge entity @s {Tags:[nu,nu_shot,nu_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"ms:shot_%s","minecraft:custom_model_data":{colors:[$(c)]},"minecraft:custom_data":{ca:"$(ca)",cb:"$(cb)",cf:"$(cf)",d:$(d)}}},brightness:{sky:15,block:15},view_range:4f,teleport_duration:1,transformation:%s}
scoreboard players operation @s nu_id = #cur nu_id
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
execute if entity @s[tag=nu_beam] run function nu:shot/trail with entity @s item.components."minecraft:custom_data"
execute if entity @s[tag=nu_bullet] run particle minecraft:small_flame ^ ^ ^-1.5 0 0 0 0 1 force
execute if entity @s[tag=nu_bullet] run particle minecraft:crit ^ ^ ^-3.5 0 0 0 0 1 force
function nu:shot/step''')
fn('shot/trail', '\n'.join(f'particle minecraft:dust_color_transition{{from_color:$(ca),to_color:$(cb),scale:1.5}} ^ ^ ^{-z} 0.08 0.08 0.08 0 1 force' for z in (1, 3, 5, 7))+'\nparticle minecraft:end_rod ^ ^ ^-4 0.1 0.1 0.1 0.01 1 force')      # 빔 꼬리
fn('shot/step', '''execute unless block ~ ~ ~ #nu:soft run return run function nu:shot/hit
execute positioned ~-1 ~-1 ~-1 if entity @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,dx=1,dy=1,dz=1] positioned ~1 ~1 ~1 run return run function nu:shot/hit
scoreboard players remove #n nu_tmp 1
execute if score #n nu_tmp matches 1.. positioned ^ ^ ^1 run return run function nu:shot/step
tp @s ^ ^ ^1''')
fn('shot/hit', '''function nu:owner
summon marker ~ ~ ~ {Tags:[ms_hitpt]}
execute as @e[type=item_display,tag=ms_deb,distance=..4.5] at @s facing entity @e[type=item_display,tag=nu_shot,sort=nearest,limit=1] feet rotated ~180 0 positioned as @s run function ms:debris/kick
execute if entity @s[tag=nu_beam] run function nu:shot/hit_beam '''+CD+'''
execute if entity @s[tag=nu_rocket] run function nu:shot/hit_rocket '''+CD+'''
execute if entity @s[tag=nu_bullet] run function nu:shot/hit_bullet '''+CD+'''
kill @s''')
fn('shot/hit_beam', dmg('distance=..3.5', '$(d)')+'''
particle minecraft:flash{color:$(cf)} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:explosion ~ ~ ~ 0.6 0.6 0.6 0 3 force
particle minecraft:lava ~ ~ ~ 0.5 0.5 0.5 0 14 force
particle minecraft:dust_color_transition{from_color:$(ca),to_color:$(cb),scale:3} ~ ~ ~ 1 1 1 0 35 force
particle minecraft:campfire_cosy_smoke ~ ~ ~ 0.5 0.5 0.5 0.03 8 force
function nu:fx/spark
playsound nu:beam_hit player @a ~ ~ ~ 2 1''')
fn('shot/hit_bullet', dmg('distance=..2', '$(d)')+'\nparticle minecraft:electric_spark ~ ~ ~ 0.1 0.1 0.1 0.6 8 force\nparticle minecraft:smoke ~ ~ ~ 0.15 0.15 0.15 0.03 5 force\nparticle minecraft:dust_plume ~ ~ ~ 0.1 0.1 0.1 0.1 4 force')
fn('shot/hit_rocket', dmg('distance=..8', '$(d)')+'''
function nu:fx/explosion
execute if score #terrain nu_tmp matches 1 run summon minecraft:tnt ~ ~ ~ {fuse:0,explosion_power:6f}''')
# ---------- 이펙트 ----------
def fxmodel(kind, s0, s1, dur, life, glow='{sky:15,block:15}', cmd=''):      # 커졌다 사라지는 발광 모델
    m = {'s': PS*K}; tr = lambda s: '{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:%s,right_rotation:[0f,0f,0f,1f]}' % f([m['s']*s]*3)
    fn(f'fx/{kind}_init', 'data merge entity @s {Tags:[nu,nu_fx,nu_fx_%s],item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"ms:fx_%s"%s}},brightness:%s,view_range:4f,transformation:%s}\nscoreboard players set @s nu_life %d\nrotate @s ~ ~' % (kind, kind, cmd, glow, tr(s0), life))
    fn(f'fx/{kind}_grow', 'data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (dur, tr(s1)))
    fn(f'fx/{kind}_fade', 'data merge entity @s {start_interpolation:0,interpolation_duration:2,transformation:%s}' % tr(.01))
    return f'execute if score @s nu_life matches {life-1} if entity @s[tag=nu_fx_{kind}] run function nu:fx/{kind}_grow\nexecute if score @s nu_life matches 3 if entity @s[tag=nu_fx_{kind}] run function nu:fx/{kind}_fade\n'
fn('fx/tick', 'scoreboard players remove @s nu_life 1\n'+fxmodel('flash', .5, 1.3, 1, 5, cmd=',"minecraft:custom_model_data":{colors:[$(c)]}')+fxmodel('fire', .8, 3.6, 4, 9)+'execute if score @s nu_life matches ..0 run kill @s')
fn('fx/muzzle', '''execute summon item_display run function nu:fx/flash_init'''+SC+'''
particle minecraft:dust_color_transition{from_color:$(ca),to_color:$(cb),scale:2.5} ~ ~ ~ 0.5 0.5 0.5 0 18 force
particle minecraft:electric_spark ~ ~ ~ 0.3 0.3 0.3 0.8 10 force
particle minecraft:flash{color:$(cf)} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:end_rod ~ ~ ~ 0.2 0.2 0.2 0.12 6 force
particle minecraft:white_smoke ~ ~ ~ 0.3 0.3 0.3 0.03 5 force''')
fn('fx/cannon', '''particle minecraft:flash{color:[1.0,0.85,0.6,1.0]} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:flame ~ ~ ~ 0.4 0.4 0.4 0.12 25 force
particle minecraft:large_smoke ~ ~ ~ 0.6 0.6 0.6 0.08 20 force''')
fn('fx/backblast', '''particle minecraft:flame ~ ~ ~ 0.3 0.3 0.6 0.15 20 force
particle minecraft:white_smoke ~ ~ ~ 0.6 0.6 1 0.18 40 force
particle minecraft:campfire_cosy_smoke ~ ~ ~ 0.6 0.6 1 0.06 14 force''')
fn('fx/vulcan', '''particle minecraft:flash{color:[1.0,0.8,0.45,1.0]} ~ ~ ~ 0 0 0 0 1 force
particle minecraft:small_flame ~ ~ ~ 0.5 0.1 0.1 0.04 8 force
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
fn('fx/mega', '''particle minecraft:flash{color:$(cf)} ~ ~ ~ 0 0 0 0 2 force
particle minecraft:dust_color_transition{from_color:$(ca),to_color:$(cb),scale:4} ~ ~ ~ 1.4 1 1.4 0 50 force
particle minecraft:electric_spark ~ ~ ~ 0.8 0.8 0.8 1 40 force''')
fn('fx/flamer', '''particle minecraft:flame ^ ^ ^3 0.8 0.8 0.8 0.3 40 force
particle minecraft:flame ^ ^ ^9 2 2 2 0.2 60 force
particle minecraft:lava ^ ^ ^8 1.5 1.5 1.5 0 10 force
particle minecraft:large_smoke ^ ^ ^12 2 2 2 0.05 12 force''')
# 근접 특수기: 강타(손가락/발톱/돌진) 와 긴 사거리 채찍/앵커, 화염방사
fn('weapon/strike_hit', '''execute summon item_display run function nu:fx/fire_init
function nu:fx/mega'''+SC+'\n'+dmg('distance=..9', '$(d)')+'''
execute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..9] at @s run function nu:fx/spark
particle minecraft:explosion ~ ~ ~ 2 2 2 0 8 force
playsound nu:explosion player @a ~ ~ ~ 1 1.3''')
fn('weapon/lash_hit', dmg('distance=..5', '$(d)')+'''
particle minecraft:dust_color_transition{from_color:$(ca),to_color:$(cb),scale:3} ~ ~ ~ 2 1 2 0 40 force
execute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..5] at @s run function nu:fx/spark''')
fn('weapon/burn_hit', dmg('distance=..5', '$(d)')+'\nexecute as @e[type=!#nu:ignore,tag=!nu_pilot,tag=!ms_deck,distance=..5] run data merge entity @s {Fire:100s}')
drone.install(globals())
if TALLU: psycho.install(globals())
# ---------- 기체별 ----------
NM = dict(enumerate(('saber', 'rifle', 'bazooka', 'funnel', 'vulcan'), 1)); CO = {1: 'gold', 2: 'gold', 3: 'red', 4: 'aqua', 5: 'yellow'}; DEF = {1: 'melee', 2: 'beam', 3: 'bz', 4: 'funnel', 5: 'vulcan'}
MCI = CLX.order(metad).index(CLS)
def marked(c, code): return (c & ~0x070707) | (code & 7) << 16 | (code >> 3 & 7) << 8 | code >> 6
def dmgof(u, kind): return max(1, round(stats.damage(u, kind)*DMG))
def weapon(u, s, kind, o):
    global TALLNOW
    if not u.get('tall'): return weapon_(u, s, kind, o)
    TALLNOW = True
    with CLX.Tall(M, u): r = weapon_(u, s, kind, o)
    TALLNOW = False; return r
def weapon_(u, s, kind, o):
    """무장 하나의 발사 명령. s=슬롯, kind=종류, o=옵션(src: 나가는 곳)"""
    P, rec = u['parts'], u['rec']; src = o.get('src') or {1: 'hand', 2: 'rifle' if 'rifle' in P else 'hand', 3: 'bazooka' if 'bazooka' in P else 'chest', 4: 'arm', 5: 'head' if kind in ('vulcan', 'mg', 'gat', 'beam') else 'hood'}[s]; pz = {}
    if s == 2: pz = dict(r='rifle')
    if s == 3: pz = dict(r='bazooka' if 'bazooka' in P else 'mega')
    if src in ('hand', 'rifle'): pz = dict(r='rifle')
    if src == 'arm': pz = dict(s='aim')
    tfk = TR.TF.get(u['id'])
    part, pos = {'rifle': ('rifle', rec.get('rifle', (0, .7, 8))), 'hand': ('farmR', rec.get('hand', (-4.2, 10.2, 0))), 'bazooka': ('bazooka', rec.get('bazooka', (0, 0, 5))), 'chest': ('torso', rec.get('chest', (0, 17.0, 2.1))), 'arm': ('farmL', rec.get('arm', (4.4, 10.2, 0))), 'head': ('head', (0, rec['vul'][1], rec['vul'][2]+.2)), 'hood': ('torso', rec.get('hood', (4.2, 19.6, 1.6))), 'leg': ('torso', rec.get('leg', (2.4, 8.5, 1.8))), 'back': ('torso', rec.get('back', (2.0, 21.5, -1.5)))}[src]
    out = [CUR.strip(), 'function nu:weapon/aim']; x, y, z = pos; ax = {'hand': 2, 'arm': 2}.get(src, 0)
    def mz(part, p, cmd):      # 인간형은 몸 변형별, 변신 기체는 변신 형태의 총구까지
        t = at_muzzle(part, p, cmd, **pz)
        return t if not tfk else t.replace('execute if score', 'execute if score @s nu_tf matches 0 if score').replace('execute at @e', 'execute if score @s nu_tf matches 0 at @e')+f'\nexecute if score @s nu_tf matches 1 at @s rotated ~ 0 positioned {tpoint(tfk, part, p)} {cmd}'
    def sh(k, offs): out.extend(mz(part, (x+a, y, z+b) if ax else (x+a, y+b, z), fire(k)) for a, b in offs)
    def fx(n, sc=''): out.append(mz(part, pos, f'run function nu:fx/{n}{sc}'))
    kick = {2: 'rifle_k', 3: 'rifle_k' if src in ('hand', 'rifle') else 'bazooka_k' if 'bazooka' in P else 'mega_k', 5: 'rifle_k' if src in ('hand', 'rifle') else None}.get(s); q = .3; cd = 10; rk = 2; pair = [(0, 0), (-2*x, 0)] if x > 1 and src in ('hood', 'back', 'leg') else [(0, 0)]
    if kind in ('beam', 'beam2', 'beam3', 'rapid', 'mega', 'sat'):
        n = {'beam': [(0, 0)], 'rapid': [(0, 0)], 'beam2': [(-.4, 0), (.4, 0)], 'beam3': [(0, .4), (-.7, -.2), (.7, -.2)], 'mega': [(0, 0), (-.9, .4), (.9, .4), (-.6, -.6), (.6, -.6)], 'sat': [(0, 0)]+[(1.3*np.cos(t), 1.3*np.sin(t)) for t in np.arange(8)*np.pi/4]}[kind]
        n = [(a+p[0], b) for p in pair for a, b in n]; cd, rk = {'beam': (10, 2), 'rapid': (4, 2), 'beam2': (12, 2), 'beam3': (16, 3), 'mega': (45, 5), 'sat': (160, 8)}[kind]; sh('beam', [(round(float(a), 2), round(float(b), 2)) for a, b in n]); fx('muzzle', SC)
        if kind in ('mega', 'sat'): fx('mega', SC); out.append(snd('bazooka', .7, 1.3))
        out.append(snd('beam_rifle', 1, {'beam': 1, 'rapid': 1.25, 'beam2': .95, 'beam3': .85, 'mega': .65, 'sat': .5}[kind]))
        if kind == 'sat': out.append(snd('explosion', .7, .6))
    elif kind in ('mg', 'gat', 'vulcan'):
        n = {'mg': [(0, 0), (.15, .1)], 'gat': [(0, .3), (-.3, -.2), (.3, -.2)], 'vulcan': [(-.6, 0), (.6, 0)]}[kind]; cd, rk = {'mg': (3, 2), 'gat': (1, 2), 'vulcan': (0, 2)}[kind]; sh('bullet', [(a+p[0], b) for p in pair for a, b in n]); fx('vulcan'); out.append(snd('vulcan', 2, {'mg': .8, 'gat': 1.1}.get(kind, 1)))
        if s == 5 and src == 'head': out += ['function nu:set/h_shake', 'scoreboard players set @s nu_hs -1']
    elif kind in ('bz', 'grenade', 'missile'):
        n = {'bz': [(0, 0)], 'grenade': [(0, 0)], 'missile': [(0, .5), (0, -.5)]}[kind]; n = [(a+p[0], b) for p in (pair if len(pair) > 1 or kind != 'missile' else [(-.6, 0), (.6, 0)]) for a, b in n]; cd, rk = {'bz': (30, 4), 'grenade': (25, 3), 'missile': (60, 4)}[kind]; sh('rocket', n); fx('cannon'); out.append(snd('bazooka', .9, {'missile': 1.35}.get(kind, 1)))
        if part == 'bazooka': out.append(mz(part, rec['backb'], 'run function nu:fx/backblast'))
    elif kind in ('fist', 'whip', 'flame'):
        hit = {'fist': 'strike', 'whip': 'lash', 'flame': 'burn'}[kind]; cd, rk = {'fist': (40, 8), 'whip': (22, 6), 'flame': (3, 2)}[kind]; out = [CUR.strip(), 'function nu:owner']
        for dist in {'fist': (10,), 'whip': (8, 15, 22), 'flame': (7, 13)}[kind]: out += ([f'execute if score @s nu_tf matches 1.. at @s rotated ~ 0 positioned ^ ^@-13 ^{dist*K:.1f} run function nu:weapon/{hit}_hit'+SC] if tfk else [])+[AIM.hit(-13*K, dist*K, f'run function nu:weapon/{hit}_hit'+SC).replace('execute at', 'execute if score @s nu_tf matches 0 at' if tfk else 'execute at')]
        if kind == 'flame': fx('flamer'); out.append('playsound nu:jet_loop player @a ~ ~ ~ 0.8 1.4')
        else: fx('mega', SC); out.append('playsound nu:saber_swing player @a ~ ~ ~ 2 0.8')
    else: raise SystemExit(f"MSERR {u['id']} 무장 종류 {kind}")
    cd = o.get('cd', cd); out.insert(1, f'data modify storage nu:tmp sc.d set value {dmgof(u, kind)}'); out.insert(1, f'scoreboard players set @s nu_c{s} {cd}')
    if kick: out += [f'scoreboard players set @s nu_rk {rk}', f'function nu:set/r_{kick}']
    return '\n'.join(out), cd
from mech_base import ORDER as _O
def decks(u):      # 플레이어가 설 수 있는 어깨 위 받침: (x, y, z, 크기). 보이지 않는 셜커(크기 배율)를 운반용 표시 엔티티에 태워 매 틱 어깨 위로 옮긴다
    out = []
    if u.get('ship'): return out
    for p in ('hoodL', 'hoodR'):
        e = u.get('ext', {}).get(p)
        if not e or p not in u['parts']: continue
        R, t, _ = W0[p]; lo, hi = np.array(e[0], float), np.array(e[1], float); C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])+np.array(M.J[p][2], float)
        Wc = (R@C.T).T+t; mn, mx = Wc.min(0), Wc.max(0); S = max(1., min(8., float(min(mx[0]-mn[0], mx[2]-mn[2]))*K*.8)); c = (mn+mx)/2*K
        out.append((round(float(c[0]), 2), round(float(mx[1]*K-SEAT-S), 2), round(float(c[2]), 2), round(S, 2)))
    return out
SHULK = lambda S: '{id:"minecraft:shulker",Tags:[ms_deck],NoAI:1b,Silent:1b,Invulnerable:1b,PersistenceRequired:1b,attributes:[{id:"minecraft:scale",base:%sd}],active_effects:[{id:"minecraft:invisibility",amplifier:0b,duration:-1,show_particles:0b,show_icon:0b,ambient:1b}]}' % S
UNI_KO = {u['id']: u['ko'] for f in glob.glob(metad+'/[a-z]*.json') for u in json.load(open(f, encoding='utf8')).values() if u}      # 합체 기체 이름
EXT = {}; INFO_ = {}; DECKS_ = {}
for u in UN:
    id = u['id']; P = u['parts']; col = [int(u['beam'][i:i+2], 16) for i in (0, 2, 4)]; W = {int(k): ((DEF[int(k)], v, {}) if isinstance(v, str) else (v[0], v[1], v[2] if len(v) > 2 else {})) for k, v in u['w'].items()}
    cv = lambda q: '['+','.join('%.2f' % (x/255*(1-q)+q) for x in col)+']'; cb, ca = cv(0), cv(.75)
    cd = '{m:"%s",c:%d,ca:"%s",cb:"%s",cf:"%s",d:%d,dm:%d,df:%d,ds:%d,dl:%d,hp:%d}' % (id, (col[0] << 16 | col[1] << 8 | col[2]) | 0x070707, ca, cb, cv(.5)[:-1]+',1.0]', dmgof(u, 'beam'), dmgof(u, 'melee'), dmgof(u, 'funnel'), dmgof(u, 'stomp'), dmgof(u, 'land'), stats.hp(u)); cd = cd[:-1]+equip.cd(id)+'}'
    tags = ['nu', 'nu_root', 'nu_new', 'ms_any', VER]+['nu_bz']*('bazooka' in P)+['nu_mel']*bool(u['mel'])+['nu_gun']*('rifle' in P); tfk = TR.TF.get(id)
    SRC = {s: o.get('src') or {2: 'rifle' if 'rifle' in P else 'hand', 4: 'arm'}.get(s) for s, (k, _, o) in W.items() if k not in ('melee', 'fist', 'whip', 'funnel')}; tags += [f'nu_r{s}' for s, q in SRC.items() if q in ('hand', 'rifle') and s in (3, 5)]+[f'nu_l{s}' for s, q in SRC.items() if q == 'arm']
    if tfk: tags += ['nu_tf', 'nu_tf_'+tfk]+['nu_tfly']*(tfk in TR.FLY)+['nu_troll']*(TR.GAIT.get(tfk) == 'roll')+['nu_tgal']*(TR.GAIT.get(tfk) == 'gallop')
    cb = u.get('combo') if u.get('combo', {}).get('role') in ('leader', 'combined') else None
    if cb: cb = {**cb, 'cid': cb.get('cid', id)}
    mt = MATE.get(id); assert not (tfk and mt), id
    if tfk or cb or mt: tags.append('nu_xs')
    if mt: tags.append('nu_fm')
    if u.get('tall'): tags += ['nu_tall', 'nu_ntd']
    DK = decks(u); DECKS_[id] = [[x, round(y+SEAT+S_, 2), z, S_] for x, y, z, S_ in DK]      # 베드락: 받침 윗면 높이(발 기준)
    if u.get('ship') or u.get('tall'): tags.append('nu_nr')
    if DK: tags.append('nu_dk')
    if u.get('tall') or mt and mt[0].get('tall'): tags.append('nu_stg')
    if drone.key(u): tags += drone.tags(u)
    INFO_[id] = (tags, cd); PS_ = [p for p in _O if p in P or mt and p in mt[0]['parts']]
    fn(f'm/{id}/spawn', f'''summon item_display ~ ~{SEAT} ~ {{Tags:[{','.join(tags)}],teleport_duration:2,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"ms:void","minecraft:custom_data":{cd[:-1]+',pc:['+','.join(map(str, GREY))+'],ps:0}'}}}}},Passengers:[{','.join(disp(u, p, p not in P) for p in PS_)}]}}
scoreboard players add #next nu_id 1
execute as @e[type=item_display,tag=nu_new] run function nu:spawn_init
'''+''.join(f'summon item_display ~ ~{SEAT} ~ {{Tags:[ms_dkc,ms_dk{i},nu_dkn],teleport_duration:1,Passengers:[{SHULK(S)}]}}\n' for i, (_, _, _, S) in enumerate(DK))+('scoreboard players operation @e[type=item_display,tag=nu_dkn] nu_id = #next nu_id\ntag @e[type=item_display,tag=nu_dkn] remove nu_dkn\n' if DK else '')+f'''playsound nu:dock player @a ~ ~ ~ 2 0.8
particle minecraft:white_smoke ~ ~1 ~ 4 0.5 4 0.05 60 force''')
    PT.setdefault(id, {p: list(c) for p, c in P.items()})      # 도색 정보가 없는 기체(외부 팩)는 원래 색 그대로
    S_ = pslots(pfam(id)); pl_ = PTPAL.get(pfam(id)) or PTPAL.get(id) or {}; MK_ = lambda l: '\n'.join(f'execute on passengers if entity @s[tag=nu_p_{p}] run function nu:paint/mk {{l:{l},b:{pcode(p)}}}' for p in _O if p in P)
    fn(f'm/{id}/pco', 'data modify entity @s item.components."minecraft:custom_data".pc set value [%s]' % ','.join(str(int(pl_[k], 16) if k in pl_ else GREY[i]) for i, k in enumerate((S_+[None]*3)[:3])))      # 원작 색
    pt_fn(f'm/{id}/pt', id, S_, _O)
    fn(f'm/{id}/mark', f'function nu:paint/calc {{m:"{id}"}}\nfunction nu:m/{id}/pt with storage nu:pt v\n'+MK_(2))      # 조종 중: 칠 + 조종석 시점 표식
    if u.get('tall'): pt_fn(f'm/{id}/pta', id, S_, _O, rc=lambda c, fr=u['fr']: psycho.recolor(c, fr)); fn(f'm/{id}/aw', f'tag @s add nu_aw\nfunction nu:paint/calc {{m:"{id}"}}\nfunction nu:m/{id}/pta with storage nu:pt v\n'+MK_(15))
    damage.unit(globals(), f'm/{id}', id, P, W0, lambda p: f'ms:{id}/{p.lower()}', set(u.get('dec', ())), 'arm' in SRC.values(), bool(u.get('ship')))
    if True:      # 받침: 서 있을 때는 어깨 위, 변신 중에는 땅속으로 치운다 (받침 없는 기체는 빈 함수: nu_dk 태그가 없어 불리지 않음)
        R_ = SEAT+12*K; fn(f'm/{id}/deck', ('scoreboard players operation #id nu_id = @s nu_id\n' if DK else '')+'\n'.join(f'execute as @e[type=item_display,tag=ms_dk{i},distance=..{R_:.0f}] if score @s nu_id = #id nu_id run function nu:deck/at {{x:{x},y:{y},z:{z},d:{-(SEAT+S+3):.1f}}}' for i, (x, y, z, S) in enumerate(DK)))
    fn(f'm/{id}/title', f'title @s subtitle {{"text":{json.dumps(u["ko"], ensure_ascii=False)},"color":"gray"}}\ntitle @s title {{"text":{json.dumps(big_(u["en"]), ensure_ascii=False)},"color":"white"}}')
    icon = {1: 'saber' if 'saber' in P else 'head', 2: 'rifle' if 'rifle' in P else 'torso', 3: 'bazooka' if 'bazooka' in P else 'torso', 4: 'funnel0' if 'funnel0' in P else 'shield' if 'shield' in P else 'head', 5: 'head'}
    def wi(k, name, color, model, d=0): return 'minecraft:warped_fungus_on_a_stick[custom_data={nu_w:1b,nu:"%s"},item_model="ms:%s/%s",custom_name={"text":"%s","color":"%s","italic":false},lore=[{"text":"우클릭: 공격","color":"gray","italic":false}%s],max_stack_size=1,unbreakable={},enchantments={"minecraft:vanishing_curse":1},enchantment_glint_override=false,tooltip_display={hidden_components:["minecraft:unbreakable","minecraft:enchantments"]}]' % (k, id, model, name, color, ',{"text":"대미지 %d","color":"red","italic":false}' % d if d else '')
    shi = lambda scr: shield_item(scr).replace('item_model="nu:shield"', f'item_model="ms:{id}/cockpit"').replace('@SHIELD@', '방패' if 'shield' in P else '방어 자세')
    fn(f'm/{id}/kit', f'''execute unless {HAS('weapon.offhand','shield')} unless {HAS('weapon.mainhand','shield')} run function nu:m/{id}/kit_shield
'''+'\n'.join(f'execute unless items entity @s hotbar.{i} * run item replace entity @s hotbar.{i} with {wi(NM[s], W[s][1], CO[s], icon[s], dmgof(u, W[s][0]))}' for i, s in enumerate(sorted(W)))+(f'\nexecute unless items entity @s hotbar.5 * run item replace entity @s hotbar.5 with '+wi('form', '변신: '+TR.UNAME.get(id, TR.NAME[tfk])+' 형태', 'light_purple', 'head').replace('우클릭: 공격', '우클릭: 변신 / 복귀') if tfk else f'\nexecute unless items entity @s hotbar.5 * run item replace entity @s hotbar.5 with '+wi('form', '변신: '+mt[1], 'light_purple', 'head').replace('우클릭: 공격', '우클릭: 변신') if mt else '')+(f'\nexecute unless items entity @s hotbar.6 * run item replace entity @s hotbar.6 with '+wi('combo', ('합체: '+UNI_KO.get(cb['cid'], cb['cid'])) if cb['role'] == 'leader' else '분리', 'aqua', 'torso').replace('우클릭: 공격', '우클릭: 합체 / 분리 (주변에 구성 기체가 있어야 함)' if cb['role'] == 'leader' else '우클릭: 분리') if cb else '')+(f'\nexecute unless items entity @s hotbar.7 * run item replace entity @s hotbar.7 with '+wi('unit', '분리 유닛 조종: '+drone.NAME[drone.key(u)], 'light_purple', 'waist' if 'waist' in P else 'torso').replace('우클릭: 공격', '들고 있으면 이동 키로 유닛 조종, 우클릭: 유닛 발사') if drone.key(u) else ''))
    if u.get('tall'): q_ = f"{dp}/data/{CLS}/function/m/{id}/kit.mcfunction"; open(q_, 'a', encoding='utf8', newline='\n').write(ns('execute unless items entity @s hotbar.6 * run item replace entity @s hotbar.6 with '+wi('field', '사이코 필드', '#FF6E8A', 'torso').replace('우클릭: 공격', '우클릭: 방어막 켜기 / 끄기, 각성'))+'\n')
    fn(f'm/{id}/kit_shield', f'''clear @s *[custom_data~{{nu_w:1b}}]
execute unless items entity @s weapon.offhand * run item replace entity @s weapon.offhand with {shi('none')}
scoreboard players set #rescr nu_tmp 1''')
    if u.get('tall'): fn(f'm/{id}/scr_ntd', f'item replace entity @s weapon.offhand with '+shi('ntd').replace('nu:misc/display', 'nu:misc/ntd'))
    for n in ('none',)+tuple(NM.values()): fn(f'm/{id}/scr_{n}', f'item replace entity @s weapon.offhand with {shi(n)}')
    fl = []; hd = []
    for s in sorted(W):
        kind, name, o = W[s]; c = CO[s]; cdn = 1
        if kind == 'melee': body = 'weapon/saber'
        elif kind == 'funnel': assert s == 4 and 'funnel0' in P, id; body = 'weapon/funnel'
        else: t, cdn = weapon(u, s, kind, o); body = f'm/{id}/w{s}'; fn(body, t)
        fl.append(f'execute if score @s nu_wpn matches {s} if score @s nu_c{s} matches 0 run function nu:{body}')
        hd.append(f'execute if score @s nu_wpn matches {s} {f"if score @s nu_c{s} matches 0 " if cdn else ""}run title @a[tag=nu_me] actionbar {{"text":"{name}  ■ 발사 가능","color":"{c}"}}')
        if cdn: hd.append(f'execute if score @s nu_wpn matches {s} if score @s nu_c{s} matches 1.. run title @a[tag=nu_me] actionbar {{"text":"{name}  □ 충전 중","color":"gray"}}')
    hd.append('execute if score @s nu_wpn matches 6 run title @a[tag=nu_me] actionbar {"text":"방어 태세","color":"white"}')
    if cb:
        fl.append(f"execute if score @s nu_wpn matches 8 if score @s nu_tf matches 0 run function ms:combo/{cb['cid']}/{'try' if cb['role'] == 'leader' else 'split'}")
        hd.append(f'execute if score @s nu_wpn matches 8 run title @a[tag=nu_me] actionbar {{"text":"' + (('합체: '+UNI_KO.get(cb['cid'], cb['cid'])) if cb['role'] == 'leader' else '분리') + '  ■ 우클릭 (인간형일 때)","color":"aqua"}')
    if drone.key(u):
        fl.append(f'execute if score @s nu_wpn matches 9 run function nu:drone/shoot {CD}')
        hd += [f'execute if score @s nu_wpn matches 9 if entity @s[tag=nu_dron] run title @a[tag=nu_me] actionbar {{"text":"{drone.NAME[drone.key(u)]} 조종 중  ■ WASD·스페이스·Ctrl 이동 / 우클릭 발사","color":"light_purple"}}', f'execute if score @s nu_wpn matches 9 unless entity @s[tag=nu_dron] run title @a[tag=nu_me] actionbar {{"text":"{drone.NAME[drone.key(u)]}  □ 분리 상태에서 이동 키나 방향키로 조종","color":"gray"}}']
    if u.get('tall'): fl.append('execute if score @s nu_wpn matches 10 run function nu:psycho/use'); hd += psycho.hud()
    if mt:
        fl.insert(0, 'execute if score @s nu_tt matches 1.. run return 0'); fl.append('execute if score @s nu_wpn matches 7 run function nu:form/start')
        hd += [f'execute if score @s nu_wpn matches 7 if score @s nu_tt matches 0 run title @a[tag=nu_me] actionbar {{"text":"변신: {mt[1]}  ■ 우클릭","color":"light_purple"}}', 'execute if score @s nu_wpn matches 7 if score @s nu_tt matches 1.. run title @a[tag=nu_me] actionbar {"text":"변신 중...","color":"gray"}']
    if tfk:
        fl.append('execute if score @s nu_wpn matches 7 run function nu:tf/start')
        hd += [f'execute if score @s nu_wpn matches 7 if score @s nu_tf matches {a} if score @s nu_tt matches 0 run title @a[tag=nu_me] actionbar {{"text":"{t}  ■ 우클릭","color":"light_purple"}}' for a, t in ((0, TR.UNAME.get(id, TR.NAME[tfk])+' 형태로 변신'), (1, '인간형으로 복귀'))]+['execute if score @s nu_wpn matches 7 if score @s nu_tt matches 1.. run title @a[tag=nu_me] actionbar {"text":"변신 중...","color":"gray"}']
    efl, ehd = equip.unit(globals(), u, wi, weapon); fl += efl; hd += ehd
    fn(f'm/{id}/fire', '\n'.join(fl)); fn(f'm/{id}/hud', '\n'.join(hd))
    if id in EQKIT: open(f"{dp}/data/{CLS}/function/m/{id}/kit.mcfunction", 'a', encoding='utf8', newline='\n').write(ns(EQKIT[id])+'\n')
    if u.get('tall'):      # 남은 시간 표시
        q_ = f"{dp}/data/{CLS}/function/m/{id}/hud.mcfunction"; t_ = open(q_, encoding='utf8').read(); open(q_, 'w', encoding='utf8', newline='\n').write(t_.replace('{"text":"    내구 "', ns('{"text":"    NT-D ","color":"#FF4FC8"},{"score":{"name":"#nt","objective":"nu_tmp"},"color":"#FF4FC8"},{"text":"초","color":"#FF4FC8"},{"text":"    내구 "')))
    for p, (a, b) in u['ext'].items(): e = EXT.setdefault(p, [[99.]*3, [-99.]*3]); e[0] = np.minimum(e[0], a); e[1] = np.maximum(e[1], b)
# ---------- 모습이 바뀌는 변신 (디스트로이 모드 등): 타고 있는 채로 모델, 무장, 체력을 갈아입는다 ----------
if MATE:
    fn('form/start', """execute if score @s nu_tt matches 1.. run return 0
scoreboard players set @s nu_tt 24
scoreboard players set @s nu_cr 16
scoreboard players set @s nu_sw 0
scoreboard players set @s nu_rk 0
"""+snd('boot', 1, 1.2, '~ ~@-8 ~')+('\nexecute if entity @s[tag=nu_stg] run return run function nu:form/start_s' if TALLU else '')+cine.START(38))
    if TALLU:      # 디스트로이 모드: 장갑이 두 단계로 벌어진 뒤 완성된다. 5분이 지나면 저절로 풀리고, 풀리면 잠시 앞이 보이지 않는다
        NTD, WARN = 6000, (1200, 600, 200)
        NS_, SP_ = 12, 4; ST_ = [18+SP_*(NS_+1-k) for k in range(1, NS_+1)]; TT_ = ST_[0]+2      # 중간 모델 6개가 7틱 간격으로 (파츠가 아래에서 위로 차례로 열린다)
        fn('form/start_s', f'scoreboard players set @s nu_tt {TT_}\nscoreboard players set @s nu_cr 0'+cine.START(TT_+14))
        GP = lambda n, a: f'execute if score @s nu_tt matches {n} rotated ~ 0 positioned ^ ^@-11 ^ run particle minecraft:{a}'
        def HORN_():      # 뿔이 촥 갈라질 때: 외뿔 자리에서 V 자 끝까지 부채꼴 잔상 (18 = 완성 틱, 뒤로 갈수록 끝 쪽만 옅게)
            o = []
            for t in range(4):
                for s in (-1, 1):
                    for a in range(90, 29, -6):
                        if t and a > 90-15*t: continue
                        for r in ((2.2,) if t else (1.0, 1.6, 2.2)):
                            q = math.radians(a); x, y, z = s*r*math.cos(q)*K, (21.6+r*math.sin(q)*.9-22.3)*K, .9*K
                            c = '[1.0,0.48,0.69]' if t else '[1.0,0.23,0.42]'; o.append(f'execute if score @s nu_tt matches {18-t} rotated ~ 0 positioned ^{x:.2f} ^{y:.2f} ^{z:.2f} run particle minecraft:dust_color_transition{{from_color:{c},to_color:[1.0,0.1,0.25],scale:{1.4 if t else 2.0}}} ~ ~ ~ 0 0 0 0 1 force')
            for s in (-1, 1): q = math.radians(32); o.append(f'execute if score @s nu_tt matches 18 rotated ~ 0 positioned ^{s*2.2*math.cos(q)*K:.2f} ^{(21.6+2.2*math.sin(q)*.9-22.3)*K:.2f} ^{.9*K:.2f} run particle minecraft:end_rod ~ ~ ~ 0.1 0.1 0.1 0.08 12 force')
            return o
        fn('form/tick_s', '\n'.join([f'$execute if score @s nu_tt matches {TT_-1} run function nu:m/$(m)/st0']+[f'$execute if score @s nu_tt matches {n} run function nu:m/$(m)/st{k}' for k, n in enumerate(ST_, 1)]+['$execute if score @s nu_tt matches 18 run function nu:m/$(m)/change',
            GP(f'8..{TT_-2}', 'dust_color_transition{from_color:[1.0,0.35,0.75],to_color:[1.0,0.1,0.25],scale:2.2} ~ ~ ~ 2.4 5 2.4 0 7 force'), GP(f'10..{TT_-6}', 'end_rod ~ ~ ~ 2.5 5 2.5 0.03 2 force')]+[GP(n, 'electric_spark ~ ~ ~ 1.8 4.5 1.8 0.7 24 force') for n in ST_+[18]]+[GP(18, 'flash{color:[1.0,0.3,0.6,1.0]} ~ ~ ~ 0 0 0 0 2 force')]
            +['execute if score @s nu_tt matches %d run %s' % (n, snd('undock', 1.6, p, '~ ~@-8 ~')) for n, p in zip(ST_, [round(.7+.3*i/(NS_-1), 2) for i in range(NS_)])]+HORN_()+['execute if score @s nu_tt matches 18 run '+snd('saber_on', 2, .7, '~ ~@-8 ~'), 'execute if score @s nu_tt matches 0 run scoreboard players set @s nu_ln -1']))
        fn('form/timer', f"""execute if score @s nu_tt matches 1.. run return 0
execute if score @s nu_nt matches ..0 run return run function nu:form/start
scoreboard players remove @s nu_nt 1
"""+'\n'.join(f'execute if score @s nu_nt matches {t} run title @a[tag=nu_me] times 5 40 10\nexecute if score @s nu_nt matches {t} run title @a[tag=nu_me] title ""\nexecute if score @s nu_nt matches {t} run title @a[tag=nu_me] subtitle {{"text":"NT-D 한계까지 {t//20}초","color":"#FF4FC8"}}' for t in WARN))
        EQ_ = lambda ov: 'item modify entity @s weapon.offhand {"type":"minecraft:set_components","components":{"minecraft:equippable":{"slot":"offhand","equip_sound":"minecraft:intentionally_empty","swappable":false%s}}}' % (f',"camera_overlay":"{ov}"' if ov else '')
        HS_ = 'execute on passengers if entity @s[type=player] if items entity @s weapon.offhand *[custom_data~{nu:"shield"}] run '
        fn('form/dark', 'scoreboard players remove @s nu_bk 1\n'+HS_+EQ_(None)+'\n'+HS_+'item modify entity @s weapon.offhand {"type":"minecraft:set_components","components":{"minecraft:item_model":"ms:void"}}\nexecute on passengers if entity @s[type=player] run title @s clear\n$execute if score @s nu_bk matches 0 on passengers if entity @s[type=player] run function nu:m/$(m)/rekit\nexecute if score @s nu_bk matches 0 on passengers run tag @s remove nu_dark')      # 실명 동안 조종석 디스플레이(화면 테두리, 모니터 모델, 글자)를 모두 끄고, 끝나면 조종석을 다시 꾸민다
        fn('form/blind', 'tag @s remove nu_blind\nscoreboard players set @s nu_bk 120\nexecute on passengers if entity @s[type=player] run title @s actionbar ""\nexecute on passengers if entity @s[type=player] run tag @s add nu_dark\nexecute on passengers if entity @s[type=player] run effect give @s minecraft:blindness 6 0 true\nexecute on passengers if entity @s[type=player] run tellraw @s {"text":"NT-D 해제. 과부하로 잠시 앞이 보이지 않습니다.","color":"gray"}')
    fn('form/tick', """scoreboard players remove @s nu_tt 1
"""+('execute if entity @s[tag=nu_stg] run return run function nu:form/tick_s '+CD+'\n' if TALLU else '')+"""execute if score @s nu_tt matches 10..22 rotated ~ 0 positioned ^ ^@-11 ^ run particle minecraft:electric_spark ~ ~ ~ 2 4 2 0.5 8 force
execute if score @s nu_tt matches 10..22 rotated ~ 0 positioned ^ ^@-11 ^ run particle minecraft:end_rod ~ ~ ~ 3 5 3 0.02 4 force
execute if score @s nu_tt matches 10 rotated ~ 0 positioned ^ ^@-10 ^ run particle minecraft:flash{color:$(cf)} ~ ~ ~ 0 0 0 0 3 force
execute if score @s nu_tt matches 9 run function nu:m/$(m)/change
execute if score @s nu_tt matches 9 run function nu:tf/fx4""")
for id, (o, _) in MATE.items():
    A_, B_ = INFO_[id], INFO_[o['id']]; oid = o['id']; me = next(u for u in UN if u['id'] == id)
    fn(f'm/{id}/change', '\n'.join(
        [f'data modify entity @s item.components."minecraft:custom_data" merge value {B_[1]}']+[f'tag @s remove {t}' for t in A_[0] if t not in B_[0]]+[f'tag @s add {t}' for t in B_[0] if t not in A_[0]]
        +[f'execute on passengers if entity @s[tag=nu_p_{p}] run data modify entity @s item.components."minecraft:item_model" set value "ms:%s"' % (f"{oid}/{p.lower()}" if p in o['parts'] else 'void') for p in _O if p in me['parts'] or p in o['parts']]
        +['function nu:paint/apply '+CD, 'scoreboard players set #cw nu_tmp 0', 'execute on passengers if entity @s[type=player] run scoreboard players set #cw nu_tmp 1', f'execute if score #cw nu_tmp matches 1 run function nu:m/{oid}/mark']
        +[f'scoreboard players set @s nu_{k} {v}' for k, v in (('ln', -1), ('ls', -1), ('hs', -1), ('lg', -1), ('us', -1), ('cr', 8), ('c1', 0), ('c2', 0), ('c3', 0), ('c4', 0), ('c5', 0), ('hc', 3 if o['mel'] else 1))]
        +['scoreboard players operation #o nu_tmp = @s nu_hx', f'scoreboard players set @s nu_hx {stats.hp(o)*10}', 'scoreboard players operation @s nu_hp *= @s nu_hx', 'execute if score #o nu_tmp matches 1.. run scoreboard players operation @s nu_hp /= #o nu_tmp',
          f'execute on passengers if entity @s[type=player] run function nu:m/{oid}/rekit']))      # 체력은 비율 그대로
    big = o if o.get('tall') else me if me.get('tall') else None
    if big:      # 장갑이 벌어지는 중간 단계: 모델과 관절을 함께 바꾼다. 열린 정도 순서는 되돌릴 때 반대
        seq = [(0, None)]+[(t, n) for n, t in big['stages']]+[(1, None)]; seq = seq if big is o else seq[::-1]
        def pz(t, mel):
            with CLX.Tall(M, big, t): return M.world(full(r='mstand' if mel else 'stand'))
        for i, (t, n) in enumerate(seq):
            q = o if i == len(seq)-1 else me; W_ = pz(t, big['mel'] if t > .5 else (me if big is o else o)['mel']); L_ = []
            if n: L_ += [f'execute on passengers if entity @s[tag=nu_p_{p}] run data modify entity @s item.components."minecraft:item_model" set value "ms:{n}/{p.lower()}"' for p in _O if p in big['parts']]+[f'function nu:paint/calc {{m:"{id}"}}', f'function nu:m/{n}/pt with storage nu:pt v']; pt_fn(f'm/{n}/pt', n, pslots(pfam(big['id'])), _O)      # 중간 모델도 같은 칠
            L_ += ['execute on passengers if entity @s[tag=nu_p_%s] run data merge entity @s {start_interpolation:0,interpolation_duration:%d,transformation:%s}' % (p, 6 if i == 0 else 8, trans(p, W_)) for p in _O if p in me['parts'] or p in o['parts'] if p != 'jet']
            fn(f'm/{id}/st{i}', '\n'.join(L_))
        p_ = f"{dp}/data/{CLS}/function/m/{id}/change.mcfunction"; t_ = open(p_, encoding='utf8').read(); open(p_, 'w', encoding='utf8', newline='\n').write(t_+ns(f'function nu:m/{id}/st{len(seq)-1}\n'+('scoreboard players set @s nu_nt 6000\n' if big is o else 'tag @s add nu_blind\n')+f'scoreboard players set @s nu_cr 0\n'))
    fn(f'm/{id}/rekit', ('execute store result storage nu:tmp a.id int 1 run scoreboard players get @s nu_id\nfunction nu:inv/save7 with storage nu:tmp a\n' if drone.key(me) else '')+f'function nu:m/{id}/kit_shield\nfunction nu:m/{id}/kit\nfunction nu:m/{id}/title')
# ---------- 조종석 시점에서 숨길 범위 (등급 안 모든 기체를 감싼다) ----------
eye = SEAT+1.02; H_ = []; AW = list(AIM.worlds())
if TALLU:
    with CLX.Tall(M, TALLU): AW += list(AIMT.worlds()); AW += [M.world({**q, '_body': M.BODY[v]}) for G_ in (M.LEGS, M.RIGHT, M.LEFT, M.HEAD) for q in G_.values() for v in M.BODY]
for n in _O:
    if n not in EXT: H_.append([0, 0, 0]); continue
    lo, hi = EXT[n]; pts = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])+np.array(M.J[n][2], float); R_ = 0; a, b = 99, -99
    for G_ in (M.LEGS, M.RIGHT, M.LEFT, M.HEAD, M.FUN):
        for q in G_.values():
            if n not in q and G_ is not M.LEGS: continue
            for v in M.BODY:
                A_, t, h = M.world({**q, '_body': M.BODY[v]})[n]
                if not h: w_ = ((A_@pts.T).T+t)*K; R_ = max(R_, np.hypot(w_[:, 0], w_[:, 2]).max()); a = min(a, w_[:, 1].min()-eye); b = max(b, w_[:, 1].max()-eye)
    for W_ in AW:      # 조준 자세
        if n in W_ and not W_[n][2]: w_ = ((W_[n][0]@pts.T).T+W_[n][1])*K; R_ = max(R_, np.hypot(w_[:, 0], w_[:, 2]).max()); a = min(a, w_[:, 1].min()-eye); b = max(b, w_[:, 1].max()-eye)
    for tk in sorted({TR.TF[u['id']] for u in UN if u['id'] in TR.TF and n in u['parts']}):      # 변신 형태와 중간 동작도 포함
        for W_ in TFW[tk]:
            A_, t, h = W_[n]
            if not h: w_ = ((A_@pts.T).T+t)*K; R_ = max(R_, np.hypot(w_[:, 0], w_[:, 2]).max()); a = min(a, w_[:, 1].min()-eye); b = max(b, w_[:, 1].max()-eye)
    H_.append([round(-2.5*K, 1), 0, 0] if n in M.WEAPON else [round(float(R_)+1.5, 1), round(float(a)-2, 1), round(float(b)+2, 1)])      # 손에 든 무기는 1인칭에서도 보인다: 눈 가까이만 숨김
json.dump(DECKS_, open(f'{metad}/_decks_{CLS}.json', 'w')); json.dump(H_, open(f'{metad}/_hide_{CLS}.json', 'w')); print('DP ok', CLS, 'units', len(UN))
