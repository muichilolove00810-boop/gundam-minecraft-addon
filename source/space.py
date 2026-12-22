# 우주 (자바): 차원 ms:space 의 지형(행성, 소행성)과 기체의 우주 이동. 엔진(ms_engine.py, datapack.py)은 lines/install, 데이터 파일은 ms_list.py 가 build() 로 만든다
#   올라가기: 조종 중인 기체의 좌석 높이가 UP 이상 -> 우주 아래쪽(ARR). 내려가기: 우주에서 좌석 높이가 LOW 미만 -> 지상 BACK 높이. x, z 는 그대로
#   행성은 P 블록마다 같은 배치가 되풀이된다. 어디로 올라가도 가까이에 행성이 있다. 행성마다 생물 군계가 따로라서 /locate biome ms:mars 로 찾을 수 있다
import json, os
UP, ARR, LOW, BACK = 300, 34, 10, 284; P = 1260; MINY, H = -64, 512; CY = 225; CLOUD = 192      # CLOUD: 이 높이(구름)부터 오르내리면 화면이 떨린다
# id: (이름, 타일 안 x, z, 반지름, 표면 굴곡, 하늘·안개색)
PL = dict(moon=('달', 210, 210, 48, 5, '#0a0a10'), mars=('화성', 630, 210, 66, 5, '#3a1a10'), earth=('지구형 행성', 1050, 210, 78, 4, '#10284a'),
          venus=('금성', 210, 630, 60, 3, '#4a3a12'), jupiter=('목성', 1050, 630, 112, 0, '#3a2a1c'), saturn=('토성', 630, 1050, 74, 0, '#3a301c'),
          ice=('얼음 행성', 210, 1050, 62, 4, '#16304a'), lava=('용암 행성', 1050, 1050, 54, 7, '#3a0c04'))
RING = ('saturn', 92, 140)      # 고리: 안쪽, 바깥쪽 반지름
KEYS = list(PL)+['core', 'ring', 'cloud', 'space']      # 생물 군계. 기온 값으로 고른다
T = lambda k: round(-1+2*KEYS.index(k)/(len(KEYS)-1), 4)
def install(g):
    fn, y = g['fn'], g['y']; W = 'execute on passengers if entity @s[type=player] run tag @s add ms_warp\n'
    hop = lambda dim, h, a, b, snd: W+f'execute in {dim} run tp @s ~ {h} ~\ntitle @a[tag=ms_warp] times 5 40 15\ntitle @a[tag=ms_warp] subtitle {json.dumps({"text": b, "color": "gray"}, ensure_ascii=False)}\ntitle @a[tag=ms_warp] title {json.dumps({"text": a, "color": "aqua"}, ensure_ascii=False)}\nexecute as @a[tag=ms_warp] at @s run playsound nu:{snd} player @s ~ ~ ~ 1 0.7\ntag @a remove ms_warp'
    # tp 뒤에는 기체가 새 엔티티가 되므로 mech/tick 의 맨 끝에서만 부른다
    fn('space/gate', f'''execute if dimension minecraft:overworld positioned ~-0.5 {UP} ~-0.5 if entity @s[dx=0,dy=1700,dz=0] on passengers if entity @s[type=player] on vehicle run return run function nu:space/up
execute if dimension ms:space positioned ~-0.5 -2000 ~-0.5 if entity @s[dx=0,dy={2000+LOW-1},dz=0] run function nu:space/down''')
    fn('space/up', hop('ms:space', ARR, '우주', '스페이스: 상승 · 아래를 보며 전진: 하강', 'boot'))
    fn('space/down', hop('minecraft:overworld', BACK, '대기권 재돌입', '지상으로 내려갑니다', 'jet_start'))
    # 우주에서의 상하 이동: 중력 없음. 표면에 닿으면 선다
    fn('space/move', f'''execute if score @s nu_j matches 1 if block ~ ~3 ~ #nu:pass run return run function nu:mech/rise
execute unless block ~ {y(.06)} ~ #nu:pass run return run tp @s ~ ~0.5 ~
execute if score @s nu_cl matches 1.. run return 0
scoreboard players set #q nu_tmp 0
execute if block ~ {y(-.6)} ~ #nu:pass if block ~ {y(-1.2)} ~ #nu:pass run scoreboard players set #q nu_tmp 1
execute if score #q nu_tmp matches 0 run return run function nu:space/stand
function nu:mech/airborne
execute if score @s nu_f matches 1 if entity @a[tag=nu_me,x_rotation=25..90] run return run tp @s ~ ~-0.6 ~
execute if score @s nu_f matches 1 if entity @a[tag=nu_me,x_rotation=-90..-30] if block ~ ~3 ~ #nu:pass run tp @s ~ ~0.6 ~''')
    fn('space/stand', f'''execute if block ~ {y(-.6)} ~ #nu:pass run return run tp @s ~ ~-0.6 ~
execute if block ~ {y(-.3)} ~ #nu:pass run return run tp @s ~ ~-0.3 ~
execute if block ~ {y(-.1)} ~ #nu:pass run return run tp @s ~ ~-0.1 ~
execute if score @s nu_pa matches 1 run function nu:mech/land''')
    # 구름 위에서 높이가 바뀌는 동안 조종사 화면이 떨린다. 네 번의 흔들림을 더하면 0 이라 보는 방향은 그대로다 (멈춰도 한 바퀴를 채운다)
    SH = ((.55, .4), (-.95, -.75), (.75, .15), (-.35, .2))
    fn('space/shake', f'''execute store result score #y nu_tmp run data get entity @s Pos[1] 10
scoreboard players set #q nu_tmp 0
execute if score #y nu_tmp matches {CLOUD*10}.. if dimension minecraft:overworld unless score #y nu_tmp = @s nu_yp run scoreboard players set #q nu_tmp 1
scoreboard players operation @s nu_yp = #y nu_tmp
execute if score #q nu_tmp matches 0 if score @s nu_sk matches 0 run return 0
execute if score #q nu_tmp matches 1 if score @s nu_sk matches 0 run playsound nu:jet_loop player @a[distance=..40,tag=nu_pilot] ~ ~ ~ 0.35 0.5
scoreboard players add @s nu_sk 1
'''+'\n'.join(f'execute if score @s nu_sk matches {i} on passengers if entity @s[type=player] at @s run rotate @s ~{a} ~{b}' for i, (a, b) in enumerate(SH, 1))+'\nexecute if score @s nu_sk matches 4.. run scoreboard players set @s nu_sk 0')
def lines(name, s):
    if name == 'load': s += '\nscoreboard objectives add nu_yp dummy\nscoreboard objectives add nu_sk dummy'
    if name == 'spawn_init': s += '\nscoreboard players set @s nu_yp 0\nscoreboard players set @s nu_sk 0'
    if name == 'mech/tick': s += '\nfunction nu:space/shake'
    if name == 'mech/tick': s += '\nexecute at @s run function nu:space/gate'
    if name == 'mech/vertical':
        L = s.splitlines(); i = next(i for i, l in enumerate(L) if ' nu_j matches 1' in l); L.insert(i, 'execute if score #p nu_tmp matches 1 if dimension ms:space run return run function nu:space/move'); s = '\n'.join(L)
    return s
TICK = ['execute as @a[tag=!ms_zero,tag=!any_pilot] at @s if dimension ms:space run function ms:space/on', 'execute as @a[tag=ms_zero] at @s run function ms:space/foot']
def funcs():
    A = '\n'.join(f'attribute @s minecraft:{a} modifier add ms:space {v} add_multiplied_total' for a, v in (('gravity', -.84), ('fall_damage_multiplier', -.9))); R = 'attribute @s minecraft:gravity modifier remove ms:space\nattribute @s minecraft:fall_damage_multiplier modifier remove ms:space\n'
    return {'space/on': 'tag @s add ms_zero\n'+R+A, 'space/off': 'tag @s remove ms_zero\n'+R,
        'space/foot': 'execute if entity @s[tag=any_pilot] run return run function ms:space/off\nexecute unless dimension ms:space run return run function ms:space/off\nexecute positioned ~-0.5 -2000 ~-0.5 if entity @s[dx=0,dy=1970,dz=0] run function ms:space/fall',
        'space/fall': 'function ms:space/off\neffect give @s minecraft:resistance 20 4 true\neffect give @s minecraft:fire_resistance 20 0 true\nexecute in minecraft:overworld run tp @s ~ 330 ~\ntitle @s subtitle {"text":"지상으로 떨어집니다","color":"gray"}\ntitle @s title {"text":"대기권 재돌입","color":"aqua"}',
        'space/go': f'execute in ms:space run tp @s ~ {ARR} ~'}
def build(w):      # w(경로, 문자열): data 아래에 쓴다
    j = lambda p, o: w(p, json.dumps(o, ensure_ascii=False)); m = lambda t, **k: {'type': 'minecraft:'+t, **k}
    b2 = lambda t: lambda a, b: m(t, left=a, right=b); add, sub, mul, mx = map(b2, ('add', 'sub', 'mul', 'max')); noise = lambda n, s=1.: m('noise', noise='ms:'+n, xz_scale=s, y_scale=s)
    grad = lambda ax, a, b, va, vb, **k: m('gradient', axis=ax, from_coordinate=a, to_coordinate=b, from_value=va, to_value=vb, **k)
    for n, o in dict(rock=(-5, 3), belt=(-7, 1), patch=(-5, 3), fine=(-3, 1), ore=(-3, 1), crater=(-4, 1)).items(): j(f'ms/worldgen/noise/{n}.json', {'base_octave': o[0], 'base_amplitude': .938, 'octave_count': o[1]} if o[1] > 1 else {'base_octave': o[0], 'base_amplitude': .955})
    D = {}
    for k, (_, x, z, R, amp, _) in PL.items():
        h = P//2; dx, dz = (grad(a, c-h, c+h, -float(h), float(h), tiling='repeat') for a, c in (('x', x), ('z', z)))
        j(f'ms/worldgen/density_function/flat_{k}.json', m('cache', input=add(m('square', input=dx), m('square', input=dz))))
        j(f'ms/worldgen/density_function/dist_{k}.json', m('cache', input=m('sqrt', input=add(f'ms:flat_{k}', m('square', input=grad('y', MINY, MINY+H, float(MINY-CY), float(MINY+H-CY)))))))
        D[k] = f'ms:dist_{k}'
    near = None      # 행성까지의 여유 (가까울수록 큼): 소행성을 비우는 데 쓴다
    for k, (_, x, z, R, *_r) in PL.items(): q = sub(R*1.+(70 if k == RING[0] else 0), D[k]); near = q if near is None else mx(near, q)
    ast = sub(add(noise('rock'), mul(noise('belt'), .5)), .92)
    ast = sub(ast, m('clamp', input=mul(add(near, 85.), .025), min=0., max=3.)); ast = sub(ast, grad('y', 64, 110, 2., 0.)); ast = sub(ast, grad('y', 380, 430, 0., 2.)); f = m('clamp', input=mul(ast, 1.5), min=-1., max=1.)
    for k, (_, x, z, R, amp, _) in PL.items():
        q = sub(R*1., D[k])
        if amp: q = add(q, mul(noise('patch', .8), amp*1.1))
        if k in ('moon', 'mars'): q = sub(q, mul(m('max', left=sub(noise('crater', .8), .32), right=0.), 14.))
        f = mx(f, m('clamp', input=mul(q, .08), min=-1., max=1.))
    k, a, b = RING; fd = m('sqrt', input=f'ms:flat_{k}'); mid = (a+b)/2; ring = m('min', left=sub((b-a)/2, m('abs', input=sub(fd, mid))), right=sub(1.6, m('abs', input=grad('y', MINY, MINY+H, float(MINY-CY), float(MINY+H-CY)))))
    f = mx(f, m('clamp', input=mul(sub(ring, mul(m('max', left=sub(noise('fine', .6), .25), right=0.), 6.)), .2), min=-1., max=1.))
    e = PL['earth'][3]; f = mx(f, m('clamp', input=mul(m('min', left=sub(1.8, m('abs', input=sub(D['earth'], e+13.))), right=mul(sub(noise('patch', .7), .2), 8.)), .2), min=-1., max=1.))
    j('ms/worldgen/density_function/final.json', m('interpolated', cell_size_xz=4, cell_size_y=4, input=f))
    rc = lambda i, lo, hi, a, b: m('range_choice', input=i, min_inclusive=float(lo), max_exclusive=float(hi), when_in_range=a, when_out_of_range=b); t = T('space')
    for k, (_, x, z, R, amp, _) in PL.items():
        out = rc(D[k], 0, R+9, T(k), t) if k != 'earth' else rc(D[k], 0, R+9, T(k), rc(D[k], R+9, R+20, T('cloud'), t))
        if k == RING[0]: out = rc(D[k], 0, R+9, T(k), rc(D[k], R+9, RING[2]+8, T('ring'), t))
        t = rc(D[k], 0, R-16, T('core'), out)
    st = lambda b: {'type': 'minecraft:block', 'result_state': 'minecraft:'+b}; cond = lambda c, r: m('condition', if_true=c, then_run=r); seq = lambda *r: m('sequence', sequence=list(r))
    nt = lambda n, lo, hi=9., **k: m('noise_threshold', noise='ms:'+n, min_threshold=float(lo), max_threshold=float(hi), is_3d=True); ab = lambda y: m('y_above', anchor={'absolute': y}, surface_depth_multiplier=0, add_stone_depth=False)
    ores = [cond(nt('ore', lo, hi), st(b)) for b, lo, hi in (('diamond_ore', .72, 9), ('gold_ore', .62, .66), ('iron_ore', .52, .62), ('copper_ore', -.6, -.52), ('redstone_ore', -.68, -.63), ('emerald_ore', -9, -.78))]; deep = [cond(nt('ore', lo, hi), st(b)) for b, lo, hi in (('deepslate_diamond_ore', .66, 9), ('deepslate_gold_ore', .58, .66), ('deepslate_iron_ore', .46, .58), ('raw_iron_block', -9, -.72), ('deepslate_redstone_ore', -.6, -.52))]
    y0 = lambda q, k: int(CY+q*PL[k][3]); band = lambda k, bs: seq(*[cond(ab(y0(q, k)), st(b)) for q, b in bs], st(bs[-1][1]))
    SUR = dict(moon=seq(cond(nt('fine', .5), st('andesite')), cond(nt('patch', .15), st('tuff')), cond(nt('patch', -9, -.12), st('light_gray_concrete')), st('stone')),
        mars=seq(cond(ab(y0(.9, 'mars')), st('snow_block')), cond(nt('fine', .5), st('granite')), cond(nt('patch', .15), st('red_sandstone')), cond(nt('patch', -9, -.2), st('brown_terracotta')), st('orange_terracotta')),
        earth=seq(cond(ab(y0(.9, 'earth')), st('snow_block')), cond(nt('patch', .02), seq(cond(nt('patch', .42), st('stone')), cond(nt('fine', .3), st('green_terracotta')), st('moss_block'))), cond(nt('patch', -.05, .02), st('sandstone')), cond(nt('patch', -.18, -.05), st('light_blue_concrete')), st('blue_concrete')),
        venus=seq(cond(nt('patch', .3), st('honeycomb_block')), cond(nt('fine', .5), st('yellow_terracotta')), cond(nt('patch', -9, -.25), st('sandstone')), st('smooth_sandstone')),
        jupiter=band('jupiter', [(.86, 'brown_terracotta'), (.68, 'smooth_sandstone'), (.52, 'orange_terracotta'), (.36, 'white_terracotta'), (.16, 'brown_terracotta'), (-.02, 'smooth_sandstone'), (-.2, 'orange_terracotta'), (-.34, 'white_terracotta'), (-.52, 'light_gray_terracotta'), (-.7, 'orange_terracotta'), (-.86, 'smooth_sandstone'), (-1.2, 'brown_terracotta')]),
        saturn=band('saturn', [(.8, 'yellow_terracotta'), (.55, 'cut_sandstone'), (.3, 'smooth_sandstone'), (.05, 'birch_planks'), (-.2, 'smooth_sandstone'), (-.45, 'yellow_terracotta'), (-.7, 'cut_sandstone'), (-1.2, 'yellow_terracotta')]),
        ice=seq(cond(nt('fine', .5), st('blue_ice')), cond(nt('patch', .15), st('snow_block')), cond(nt('patch', -9, -.25), st('light_blue_concrete')), st('packed_ice')),
        lava=seq(cond(nt('patch', -.05, .05), st('magma_block')), cond(nt('fine', .5), st('basalt')), cond(nt('patch', .25), st('smooth_basalt')), st('blackstone')),
        core=seq(*deep, cond(nt('patch', .35), st('magma_block')), st('deepslate')), cloud=st('white_stained_glass'), ring=seq(cond(nt('fine', .2), st('packed_ice')), cond(nt('fine', -9, -.3), st('calcite')), st('smooth_quartz')))
    j('ms/worldgen/material_rule/space.json', seq(*[cond(m('biome', biome_is='ms:'+k), r) for k, r in SUR.items()], *ores, cond(nt('patch', .25), st('tuff')), cond(nt('patch', -9, -.25), st('cobbled_deepslate')), cond(nt('fine', .4), st('andesite')), st('stone')))
    for k in KEYS:
        c = PL[k][5] if k in PL else PL['earth'][5] if k == 'cloud' else '#000000'
        j(f'ms/worldgen/biome/{k}.json', {'attributes': {'minecraft:visual/sky_color': c, 'minecraft:visual/fog_color': c, 'minecraft:gameplay/natural_mob_spawns': {'argument': {'spawn_costs': {}, 'spawns_by_category': {}}, 'modifier': 'overlay'}}, 'carvers': [], 'downfall': 0., 'effects': {'water_color': '#3f76e4'}, 'features': [], 'has_precipitation': False, 'temperature': .5})
    j('ms/worldgen/noise_settings/space.json', {'debug_functions': [], 'default_block': 'minecraft:stone', 'default_fluid': 'minecraft:air', 'disable_mob_generation': True, 'legacy_random_source': False, 'material_rule': 'ms:space', 'noise': {'height': H, 'min_y': MINY},
        'noise_router': {**{k: 0. for k in ('chunk_surface_level', 'continents', 'depth', 'erosion', 'ridges', 'vegetation')}, 'temperature': t, 'final_density': 'ms:final'}, 'sea_level': MINY, 'spawn_target': []})
    j('ms/dimension_type/space.json', {'ambient_light': .42, 'attributes': {'minecraft:visual/sky_color': '#000000', 'minecraft:visual/fog_color': '#000000', 'minecraft:visual/star_brightness': 1., 'minecraft:visual/sun_angle': 50., 'minecraft:visual/moon_angle': 230., 'minecraft:visual/cloud_color': '#00000000', 'minecraft:visual/ambient_light_color': '#5a5e68', 'minecraft:visual/sunrise_sunset_color': '#00000000',
        'minecraft:gameplay/bed_rule': {'can_set_spawn': 'never', 'can_sleep': 'never'}, 'minecraft:gameplay/respawn_anchor_works': False}, 'coordinate_scale': 1., 'has_ceiling': False, 'has_ender_dragon_fight': False, 'has_fixed_time': True, 'has_skylight': True, 'height': H, 'infiniburn': '#minecraft:infiniburn_overworld', 'logical_height': H, 'min_y': MINY, 'monster_spawn_block_light_limit': 0, 'monster_spawn_light_level': 0, 'skybox': 'overworld'})
    j('ms/dimension/space.json', {'type': 'ms:space', 'generator': {'type': 'minecraft:noise', 'settings': 'ms:space', 'biome_source': {'type': 'minecraft:multi_noise', 'biomes': [{'biome': 'ms:'+k, 'parameters': {'temperature': T(k), 'humidity': 0., 'continentalness': 0., 'erosion': 0., 'weirdness': 0., 'depth': 0., 'offset': 0.}} for k in KEYS]}}})
    for n, s in funcs().items(): w(f'ms/function/{n}.mcfunction', s+'\n')
