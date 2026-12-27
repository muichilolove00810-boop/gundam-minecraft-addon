# 추가 장비 (equip_data.json, equip_import.py 가 자료집에서 만든다): 모델과 기능 (ms_engine.py, datapack.py, ms_export.py 공용)
#  모델: 장비가 붙는 부품(torso, shinL, shinR)마다 장비만 담은 모델 <부품>_x. 부품의 아이템 정의는 composite [원래 모델, custom_model_data flags[0] 이면 장비 모델]
#        -> 장착/분리는 부품 엔티티의 flags 만 바꾼다 (도색 colors, 손상·변신의 item_model 교체와 따로 논다)
#  기능 (점수는 기체 root):
#    nu_ea 장비 상태 0 없음 1 장착 2 분리(보급 대기)   nu_em 남은 미사일   nu_ec 장비 대기 틱 (발사 간격 / 보급)
#    nu_fu 부스터 연료 (틱)  nu_fux 최대   nu_sh 실드 내구 (막는 횟수)  nu_shx 최대  nu_sb 실드 파손 남은 틱  nu_sr 실드 회복 틱   nu_emx 최대 미사일
#    root custom_data: eq 1 장비 있음, em 미사일 수, fq 장착 때 연료, sq 장착 때 실드
import json, os, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(HERE+'/equip_data.json', encoding='utf8')) if os.path.exists(HERE+'/equip_data.json') else {}
F0, S0 = 200, 10      # 장비 없을 때: 부스트 10초, 실드 10번
SALVO = 4             # 한 번 쏠 때 미사일 수
PARTS = ('torso', 'shinL', 'shinR')
def prof(uid): return DATA.get(uid)
def fuel(p): return F0+100*p['booster'] if p else F0
def shield(p): return S0+6*p['shield']+4*p['armor'] if p else S0
def cd(uid):      # root custom_data 에 덧붙일 값
    p = prof(uid)
    return '' if not p else ',eq:1,em:%d,fq:%d,sq:%d' % (p['missile'], fuel(p), shield(p))
OBJ = ['ea', 'em', 'ec', 'fu', 'fux', 'sh', 'shx', 'sb', 'sr', 'emx']

# ---------- 모델 ----------
def _hull(col, pts): return (col, np.asarray(pts, float))
def _box(col, lo, hi, rot=None, at=None):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); p = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    if rot is not None:
        import kit; c = np.asarray(at, float) if at is not None else p.mean(0); p = (p-c)@kit.rotm(*rot).T+c
    return (col, p)
def _cyl(col, c, r, y0, y1, n=8, r1=None, tilt=0):
    import kit; r1 = r if r1 is None else r1; R = kit.rotm(tilt, 0, 0); c = np.asarray(c, float); ym = (y0+y1)/2
    pts = [c+R@np.array([rr*np.cos(a), y-ym, rr*np.sin(a)])+[0, ym, 0] for y, rr in ((y0, r), (y1, r1)) for a in np.arange(n)*2*np.pi/n+np.pi/n]
    return (col, np.array(pts))
def _main(prims):
    from collections import Counter
    NO = {'frame', 'dark', 'silver', 'black', 'sensor', 'beam', 'beam_y', 'labels', 'flame', 'white_hot', 'fire', 'console', 'console2', 'hose', 'maroon'}
    c = Counter(col for col, _ in prims if (len(col) == 1 and col.islower() and col not in 'fdsk') or (len(col) > 1 and col not in NO))      # 공용 기체는 팔레트 글자, ν·사자비는 색 이름
    m = [k for k, _ in c.most_common(2)]
    return (m+['white', 'white'])[:2] if m else ['white', 'navy']
def prims(u, pr):
    """장비 모델: {부품: [(색, 점들)]} (저자 좌표, 부품 모델과 같은 자리)"""
    p = prof(u.get('form_of') or u['id']) if not u.get('form_of') else None
    if not p or u.get('ship') or 'torso' not in pr: return {}
    T = np.concatenate([q for _, q in pr['torso']]); lo, hi = T.min(0), T.max(0); Wd, Ht, Dp = hi-lo; Wd = max(Wd, 3.); a, b = _main(pr['torso']); out = {}
    tor = out.setdefault('torso', []); top, back = hi[1], lo[2]
    if p['booster']:      # 등의 대형 부스터 2기 (+ 큰 결합 장비면 2기 더)
        r = float(np.clip(Wd*.1, .45, 1.25))*(1.25 if p['booster'] > 1 else 1); n = [(.3, 0)]+([(.52, -.35*Ht)] if p['booster'] > 1 else [])
        for q in (-1, 1):
            for fx, dy in n:
                x = q*Wd*fx; z = back-r*1.1; y1 = top-.3*Ht+dy; y0 = y1-.7*Ht
                tor += [_cyl('frame', (x, 0, z), r, y0+.18*Ht, y1-.12*Ht, tilt=12), _cyl(a, (x, 0, z), r*1.08, y1-.14*Ht, y1, tilt=12), _cyl(b, (x, 0, z), r*1.06, y0+.3*Ht, y0+.4*Ht, tilt=12),
                        _cyl('frame', (x, 0, z), r*.9, y0, y0+.2*Ht, r1=r*.95, tilt=12), _cyl('dark', (x, 0, z), r*.55, y0-.12*Ht, y0+.02*Ht, r1=r*.8, tilt=12),
                        _box(b, (x-r*.12, y0+.3*Ht, z-r*1.5), (x+r*.12, y1-.05*Ht, z-r*.6))]
    if p['shield']:      # 등의 추가 실드 (바깥쪽으로 벌어진 판)
        k = min(2, p['shield']); s = float(np.clip(Wd*.34, 1.6, 3.6)); t = s*.12
        for q in (-1, 1)[:2 if k > 1 else 2]:
            x = q*(Wd*.5+s*.15); z = back-(1.9 if p['booster'] else .7)*max(.6, Wd*.12); y1 = top+.05*Ht; y0 = y1-.95*Ht
            pts = [(x+q*dx*s, y, z+e) for e in (-t, t) for dx, y in ((-.5, y1-.15*Ht), (-.2, y1), (.5, y1-.05*Ht), (.5, y0+.2*Ht), (0, y0), (-.5, y0+.25*Ht))]
            P = np.array(pts); P[:, 0] -= x; import kit; P = P@kit.rotm(0, 0, -q*10).T; P[:, 0] += x; tor.append((a, P))
            tor.append(_box(b, (x-s*.08, y0+.25*Ht, z+t), (x+s*.08, y1-.2*Ht, z+t*1.6)))
            tor.append(_box('frame', (x-s*.25, (y0+y1)/2-.06*Ht, z+t), (x+s*.25, (y0+y1)/2+.06*Ht, z+t*1.4)))
    if p['missile']:      # 어깨 뒤 위의 미사일 포드 (뚜껑 앞쪽에 탄두 구멍)
        w_, h_, d_ = Wd*.2, max(.9, Ht*.2), max(1.1, Dp*.42); n = 3 if p['missile'] >= 16 else 2
        for q in (-1, 1):
            x0 = q*Wd*.36-w_/2; y0 = top-.1*Ht; z0 = back+Dp*.05
            tor.append(_box(a, (x0, y0, z0), (x0+w_, y0+h_, z0+d_), rot=(-20, 0, 0), at=(x0+w_/2, y0, z0+d_/2)))
            tor.append(_box('frame', (x0-.08, y0-.12, z0+.1), (x0+w_+.08, y0+.1, z0+d_-.1), rot=(-20, 0, 0), at=(x0+w_/2, y0, z0+d_/2)))
            for i in range(n):
                for j in range(2):
                    cx = x0+w_*(i+.5)/n; cy = y0+h_*(.3+.42*j); r_ = min(w_/n, h_/2)*.3
                    tor.append(_box('dark', (cx-r_, cy-r_, z0+d_-.02), (cx+r_, cy+r_, z0+d_+.06), rot=(-20, 0, 0), at=(x0+w_/2, y0, z0+d_/2)))
                    tor.append(_box('red', (cx-r_*.55, cy-r_*.55, z0+d_+.04), (cx+r_*.55, cy+r_*.55, z0+d_+.1), rot=(-20, 0, 0), at=(x0+w_/2, y0, z0+d_/2)))
    for k, q in (('shinL', 1), ('shinR', -1)):      # 다리: 미사일 포드 (자료에 다리 장착이 있을 때) / 증설 장갑
        if k not in pr or not (p['leg'] or p['armor']): continue
        S = np.concatenate([v for _, v in pr[k]]); sl, sh = S.min(0), S.max(0); w, h, d = sh-sl; L = out.setdefault(k, [])
        if p['leg']:
            xo = sh[0] if q > 0 else sl[0]; y0 = sl[1]+h*.35; y1 = sl[1]+h*.75; zc = (sl[2]+sh[2])/2; pw = max(.45, w*.32)
            L.append(_box(a, (xo-(.05 if q > 0 else pw), y0, zc-d*.35), (xo+(pw if q > 0 else .05), y1, zc+d*.35)))
            for j in range(3):
                cy = y0+(y1-y0)*(j+.5)/3; r_ = min(pw, (y1-y0)/3)*.28; cx = xo+q*pw*.5
                L.append(_box('dark', (cx-r_, cy-r_, zc+d*.35-.02), (cx+r_, cy+r_, zc+d*.35+.06))); L.append(_box('red', (cx-r_*.55, cy-r_*.55, zc+d*.35+.04), (cx+r_*.55, cy+r_*.55, zc+d*.35+.1)))
        if p['armor']:
            L.append(_box(a, (sl[0]+w*.08, sl[1]+h*.2, sh[2]-.02), (sh[0]-w*.08, sl[1]+h*.85, sh[2]+max(.25, d*.16))))
            L.append(_box(b, (sl[0]+w*.3, sl[1]+h*.3, sh[2]+max(.25, d*.16)-.02), (sh[0]-w*.3, sl[1]+h*.45, sh[2]+max(.25, d*.16)+.08)))
    return {k: v for k, v in out.items() if v}

# ---------- 아이템 정의 ----------
def item_def(base, model_x, tints_x, nbase):
    """원래 정의(model 노드) + 장비 모델 (flags[0])"""
    x = {'type': 'minecraft:model', 'model': model_x, 'tints': [{'type': 'minecraft:custom_model_data', 'index': nbase+i, 'default': t} for i, t in enumerate(tints_x)]}
    return {'type': 'minecraft:composite', 'models': [base, {'type': 'minecraft:condition', 'property': 'minecraft:custom_model_data', 'index': 0, 'on_true': x, 'on_false': {'type': 'minecraft:empty'}}]}

# ---------- 기능 ----------
def flags(v): return '\n'.join(f'execute on passengers if entity @s[tag=nu_part,tag=nu_p_{p}] run data modify entity @s item.components."minecraft:custom_model_data".flags set value [{v}]' for p in PARTS)
HUDX = ',{"text":"    연료 ","color":"gray"},{"score":{"name":"#fv","objective":"nu_tmp"},"color":"gold"},{"text":"%%","color":"gold"},{"text":"    실드 ","color":"gray"},{"score":{"name":"#sv","objective":"nu_tmp"},"color":"%s"}'
def lines(name, s):
    if name == 'load': s += '\n'+'\n'.join(f'scoreboard objectives add nu_{o} dummy' for o in OBJ)
    elif name == 'mech/tick' and 'nu:eq/tick' not in s:      # 첫 줄 'tag @a remove nu_me' 앞에 줄바꿈을 만들지 않는다 (drone·psycho 는 '\ntag @a remove nu_me' 뒤쪽 하나만 노린다)
        e = 'execute unless score @s nu_fux matches 1.. run function nu:eq/init\nfunction nu:eq/tick'; k = s.find('\n')
        s = s[:k+1]+e+'\n'+s[k+1:] if s.startswith('tag @a remove nu_me\n') else e+'\n'+s
    elif name == 'mech/input': s += '\nexecute if score @s nu_s matches 1 if score @s nu_fu matches ..0 run scoreboard players set @s nu_s 0\nexecute if score @s nu_s matches 1 run scoreboard players remove @s nu_fu 1'
    elif name == 'mech/left':
        s = s.replace('execute if score @s nu_gd matches 1.. run scoreboard players set #g nu_tmp 2', 'execute if score @s nu_gd matches 1.. if score @s nu_sb matches ..0 run scoreboard players set #g nu_tmp 2')
        s = s.replace('execute if score @s nu_us matches 6 run scoreboard players set #g nu_tmp 2', 'execute if score @s nu_us matches 6 if score @s nu_sb matches ..0 run scoreboard players set #g nu_tmp 2')
        s = re.sub(r'^(\s*)execute if score #near nu_tmp matches 1 (.*run function nu:weapon/block)$', r'\1execute if score #near nu_tmp matches 1 if score @s nu_sb matches ..0 \2', s, flags=re.M); assert 'nu_sb' in s, name
    elif name == 'weapon/block': s += '\nfunction nu:eq/shield_hit'
    elif name == 'hp/hurt':      # 막으며 맞으면 (빔 포함) 실드 내구가 준다
        o = 'execute if score @s nu_lg matches 2 run scoreboard players operation #dl nu_tmp /= #2 nu_tmp'; assert o in s, name; s = s.replace(o, o+'\nexecute if score @s nu_lg matches 2 run function nu:eq/shield_hit', 1)
    elif name == 'mech/weapons':
        k = s.index('\n', s.index('{nu:"shield"}')); s = s[:k]+'\nexecute if items entity @a[tag=nu_me,limit=1] weapon.mainhand *[custom_data~{nu:"equip"}] run scoreboard players set #w nu_tmp 11'+s[k:]
    elif name == 'mech/hud':
        s = s.replace('scoreboard players set @s nu_hud 0', 'scoreboard players set @s nu_hud 0\nfunction nu:eq/hudv', 1); assert 'eq/hudv' in s
    if '"    내구 "' in s:
        s = '\n'.join(l[:-1]+HUDX % ('aqua',)+']' if '"    내구 "' in l and l.endswith(']') else l for l in s.splitlines())
    return s
def install(g, uid=None):      # uid: 기체 하나만 쓰는 엔진 (ν·사자비, datapack.py) 은 root custom_data 대신 정해진 값
    fn = g['fn']; p = prof(uid) if uid else None
    fn('eq/init', f'''scoreboard players set @s nu_fux {F0}
scoreboard players set @s nu_shx {S0}
scoreboard players set @s nu_ea 0
'''+(f'''scoreboard players set @s nu_emx {p["missile"]}
function nu:eq/on''' if p else '' if uid else '''execute store result score @s nu_emx run data get entity @s item.components."minecraft:custom_data".em
execute if data entity @s item.components."minecraft:custom_data"{eq:1} run function nu:eq/on''')+f'''
scoreboard players operation @s nu_fu = @s nu_fux
scoreboard players operation @s nu_sh = @s nu_shx
scoreboard players set @s nu_sb 0''')
    fn('eq/on', '''scoreboard players set @s nu_ea 1
scoreboard players operation @s nu_em = @s nu_emx
'''+(f'scoreboard players set @s nu_fux {fuel(p)}\nscoreboard players set @s nu_shx {shield(p)}\n' if p else '''execute store result score @s nu_fux run data get entity @s item.components."minecraft:custom_data".fq
execute store result score @s nu_shx run data get entity @s item.components."minecraft:custom_data".sq
''')+flags('1b'))
    fn('eq/tick', '''execute if score @s nu_ec matches 1.. run scoreboard players remove @s nu_ec 1
execute if score @s nu_s matches 0 if score @s nu_fu < @s nu_fux run scoreboard players add @s nu_fu 1
execute if score @s nu_s matches 0 if score @s nu_ea matches 1 if score @s nu_fu < @s nu_fux run scoreboard players add @s nu_fu 1
execute if score @s nu_fu > @s nu_fux run scoreboard players operation @s nu_fu = @s nu_fux
execute if score @s nu_sb matches 1.. run scoreboard players remove @s nu_sb 1
execute if score @s nu_sb matches 1 run function nu:eq/shield_back
execute if score @s nu_sb matches 1.. run return 0
scoreboard players add @s nu_sr 1
execute if score @s nu_sr matches 60.. if score @s nu_sh < @s nu_shx run scoreboard players add @s nu_sh 1
execute if score @s nu_sr matches 60.. run scoreboard players set @s nu_sr 0
execute if score @s nu_sh > @s nu_shx run scoreboard players operation @s nu_sh = @s nu_shx''')
    K = g['SEAT']/22.3
    fn('eq/shield_hit', f'''scoreboard players remove @s nu_sh 1
scoreboard players set @s nu_sr 0
execute if score @s nu_sh matches ..0 run function nu:eq/shield_break''')
    fn('eq/shield_break', f'''scoreboard players set @s nu_sh 0
scoreboard players set @s nu_sb 200
scoreboard players set @s nu_gd 0
playsound minecraft:item.shield.break player @a ~ ~ ~ 3 0.6
playsound nu:explosion player @a ~ ~ ~ 1 1.6
particle minecraft:explosion ~ ~{-8*K:.1f} ~ {1.5*K:.1f} {2*K:.1f} {1.5*K:.1f} 0 3 force
particle minecraft:electric_spark ~ ~{-8*K:.1f} ~ {1.5*K:.1f} {2*K:.1f} {1.5*K:.1f} 0.4 30 force
title @a[tag=nu_me] times 0 25 10
title @a[tag=nu_me] title ""
title @a[tag=nu_me] subtitle {{"text":"실드 파손: 10초 동안 막지 못함","color":"red"}}''')
    fn('eq/shield_back', '''scoreboard players operation @s nu_sh = @s nu_shx
scoreboard players set @s nu_sb 0
playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 2 0.8
title @a[tag=nu_me] actionbar {"text":"실드 복구","color":"aqua"}''')
    fn('eq/hudv', '''scoreboard players set #100 nu_tmp 100
scoreboard players operation #fv nu_tmp = @s nu_fu
scoreboard players operation #fv nu_tmp *= #100 nu_tmp
scoreboard players operation #fv nu_tmp /= @s nu_fux
scoreboard players operation #sv nu_tmp = @s nu_sh
scoreboard players operation #em nu_tmp = @s nu_em
scoreboard players operation #ec nu_tmp = @s nu_ec
scoreboard players set #20 nu_tmp 20
scoreboard players operation #ec nu_tmp /= #20 nu_tmp''')
    fn('eq/purge', f'''scoreboard players set @s nu_ea 2
scoreboard players set @s nu_ec 600
scoreboard players set @s nu_em 0
scoreboard players set @s nu_fux {F0}
scoreboard players set @s nu_shx {S0}
execute if score @s nu_fu > @s nu_fux run scoreboard players operation @s nu_fu = @s nu_fux
execute if score @s nu_sh > @s nu_shx run scoreboard players operation @s nu_sh = @s nu_shx
'''+flags('0b')+f'''
playsound nu:undock player @a ~ ~ ~ 2 0.7
playsound minecraft:block.piston.contract player @a ~ ~ ~ 2 0.6
particle minecraft:cloud ~ ~{-4*K:.1f} ~ {1.8*K:.1f} {2.5*K:.1f} {1.8*K:.1f} 0.05 40 force
particle minecraft:large_smoke ~ ~{-4*K:.1f} ~ {1.4*K:.1f} {2*K:.1f} {1.4*K:.1f} 0.02 25 force
title @a[tag=nu_me] actionbar {{"text":"추가 장비 분리 (퍼지): 30초 뒤 다시 장착할 수 있음","color":"gold"}}''')
    fn('eq/attach', '''function nu:eq/on
scoreboard players set @s nu_ec 20
playsound nu:dock player @a ~ ~ ~ 2 1
playsound minecraft:item.armor.equip_iron player @a ~ ~ ~ 2 0.7
title @a[tag=nu_me] actionbar {"text":"추가 장비 장착: 미사일 보급, 연료·실드 증가","color":"gold"}''')
def unit(g, u, wi, weapon):
    """기체별: 9번 칸 장비 아이템, 우클릭 (미사일 발사 -> 다 쓰면 분리 -> 보급 뒤 다시 장착), 화면 표시. (fire 줄, hud 줄) 을 돌려준다"""
    id = u['id']; p = prof(id); fn = g['fn']
    if not p: return [], []
    lore = ''.join(',{"text":"· %s","color":"gray","italic":false}' % n.replace('"', '') for n in p['names'])
    act = ('우클릭: 미사일 %d발 일제 사격 (%d발 탑재)' % (SALVO, p['missile']) if p['missile'] else '우클릭: 장비 분리')
    it = wi('equip', '추가 장비', 'gold', 'torso').replace('{"text":"우클릭: 공격","color":"gray","italic":false}', '{"text":"%s","color":"gray","italic":false},{"text":"다 쓰면 우클릭: 분리(퍼지), 30초 뒤 우클릭: 다시 장착","color":"gray","italic":false}%s' % (act, lore))
    g['EQKIT'][id] = 'execute unless items entity @s hotbar.8 * run item replace entity @s hotbar.8 with '+it
    fl = [f'execute if score @s nu_wpn matches 11 run function nu:m/{id}/eqf']
    t = []
    if p['missile']:
        w, cd = weapon(u, 5, 'missile', {'src': 'back', 'cd': 30}); w = w.replace('nu_c5', 'nu_ec')
        fn(f'm/{id}/eqm', w+f'\nscoreboard players remove @s nu_em {SALVO}\nexecute if score @s nu_em matches ..0 run scoreboard players set @s nu_em 0')
        t.append(f'execute if score @s nu_ea matches 1 if score @s nu_em matches 1.. if score @s nu_ec matches 0 run return run function nu:m/{id}/eqm')
    fn(f'm/{id}/eqf', '\n'.join(t+['execute if score @s nu_ea matches 1 if score @s nu_em matches ..0 if score @s nu_ec matches 0 run return run function nu:eq/purge',
                                     'execute if score @s nu_ea matches 2 if score @s nu_ec matches 0 run return run function nu:eq/attach']))
    S = '{"score":{"name":"#%s","objective":"nu_tmp"},"color":"%s"}'
    hd = [f'execute if score @s nu_wpn matches 11 if score @s nu_ea matches 1 if score @s nu_em matches 1.. run title @a[tag=nu_me] actionbar {{"text":"추가 장비  ■ 미사일 ","color":"gold","extra":[{S % ("em", "white")},{{"text":" / {p["missile"]}","color":"gray"}}]}}',
          'execute if score @s nu_wpn matches 11 if score @s nu_ea matches 1 if score @s nu_em matches ..0 run title @a[tag=nu_me] actionbar {"text":"추가 장비  ■ 우클릭: 분리 (퍼지)","color":"gold"}',
          f'execute if score @s nu_wpn matches 11 if score @s nu_ea matches 2 if score @s nu_ec matches 1.. run title @a[tag=nu_me] actionbar {{"text":"추가 장비  □ 보급 중 ","color":"gray","extra":[{S % ("ec", "white")},{{"text":"초","color":"gray"}}]}}',
          'execute if score @s nu_wpn matches 11 if score @s nu_ea matches 2 if score @s nu_ec matches 0 run title @a[tag=nu_me] actionbar {"text":"추가 장비  ■ 우클릭: 다시 장착","color":"gold"}']
    if not p['missile']: hd[0] = 'execute if score @s nu_wpn matches 11 if score @s nu_ea matches 1 run title @a[tag=nu_me] actionbar {"text":"추가 장비 장착 중  ■ 우클릭: 분리 (퍼지)","color":"gold"}'; hd.pop(1)
    return fl, hd
