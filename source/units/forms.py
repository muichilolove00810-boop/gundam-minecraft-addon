# 모습이 바뀌는 변신: 같은 자리에서 다른 모델과 무장으로 갈아입는다 (유니콘 -> 디스트로이 모드)
# 목록, 스폰 알, 제작법에는 나오지 않고 원래 기체의 변신 아이템으로만 된다. 메타는 meta_orig/_forms_<세계관>.json
from frame import *
import importlib, frame
FORMS = []
def form(base, id, ko, en, name, pal='', w=None, mel=0, back='원래 모습', **ex):
    """base: 원래 기체, name: 변신 아이템에 보이는 이름, pal: 원래 색에서 바꿀 것만. ex: tall/lift 늘어나는 관절, stage 중간 모델 [(정도, 만드는 함수)]"""
    def deco(f): FORMS.append(dict(base=base, id=id, ko=ko, en=en, name=name, pal=pal, w=w, mel=mel, back=back, build=f, ex=ex)); return f
    return deco
def of(units):      # 이 세계관에 있는 기체의 형태만 골라 기체 정의로 바꾼다
    B_ = {u['id']: u for u in units}; out = []
    for f in FORMS:
        b = B_.get(f['base'])
        if b: p = dict(b['pal']); p.update(x.split('=') for x in f['pal'].split()); out.append(dict(id=f['id'], ko=f['ko'], en=f['en'], h=b['h'], pal=p, w=f['w'] or b['w'], mel=f['mel'], build=f['build'], form_of=f['base'], form=f['name'], back=f['back'], **f['ex']))
    return out
mod = lambda u: importlib.import_module('units.'+u)
def base(id): next(u for u in frame.UNITS if u['id'] == id)['build']()
def drop(*ps): [kit.PRIMS.pop(p, None) for p in ps]
def recol(p, m): kit.PRIMS[p] = [(m.get(c, c), q) for c, q in kit.PRIMS[p]]
def halo(col, r, z=-4.6, y=18.6, w=.5, n=14, spikes=0, c2=None):      # 등 뒤의 빛 고리
    part('torso'); P_ = lambda a, k: (k*cos(a), y+k*sin(a))
    for i in range(n): a, b = 2*pi*i/n, 2*pi*(i+1)/n; H(col, [(*P_(q, k), z+e) for q in (a, b) for k in (r-w/2, r+w/2) for e in (-.1, .1)])
    for i in range(spikes): a = 2*pi*(i+.5)/spikes; H(c2 or col, [(*P_(a-.12, r+.3), z), (*P_(a+.12, r+.3), z), (*P_(a, r+2.2), z), (*P_(a, r+.6), z+.15)])

# ---------- 유니콘 계열: 하얀 장갑을 잘라 벌리고, 안쪽에 붉은 사이코 프레임을 드러낸다. o = 열린 정도 (0 유니콘, 1 디스트로이) ----------
# 관절이 함께 벌어져 7등신 -> 8등신. TALL: 관절 부착점 이동 (22m 기준), LIFT: 다리가 길어진 만큼 몸을 올리는 높이 (엔진과 베드락이 메타에서 읽는다)
TALL = {'waist': (0, -.5, 0), 'head': (0, .62, 0), 'shinL': (0, -.95, 0), 'shinR': (0, -.95, 0), 'footL': (0, -.5, 0), 'footR': (0, -.5, 0), 'rifle': (0, -.45, 0), 'saber': (0, -.45, 0), 'wingL': (0, .3, 0), 'wingR': (0, .3, 0),
        **{f'{p}{k}': (.28*q, .3, 0) for p in ('hood', 'uarm') for k, q in (('L', 1), ('R', -1))}}
LIFT = 1.95; ARMOR = set('wbs')
# 부위: 절개면 [(높이, 바깥쪽 기울기, 앞쪽 기울기)], 칸별 위아래 이동 (아래 칸부터), 좌우 중심, 바깥으로 벌리는 정도, 안쪽 프레임 폭, 세로로 갈라지는 폭
OPEN = {'torso': (((15.5, 0, 0), (17.75, .32, 0)), (-.5, 0, .42), 0, .22, .84, .16), 'waist': (((12.7, -.35, 0),), (-.42, .0), 0, .42, .78, 0), 'hood': (((18.3, .34, 0),), (-.16, .42), 4.2, .26, .84, 0), 'uarm': (((17.0, -.4, 0),), (-.3, .1), 3.95, .12, .84, 0),
        'farm': (((11.9, 0, 0), (13.7, .5, .1)), (-.45, -.45, .05), 4.2, .26, .80, 0), 'thigh': (((8.95, 0, 0), (10.6, -.5, 0)), (-.95, -.45, 0), 1.85, .18, .82, 0), 'shin': (((5.3, .45, -.25),), (-.5, 0), 2.05, .26, .80, .17)}
def cut(p, n, v):      # 볼록한 점 무리를 평면 n.x = v 로 둘로 (아래, 위)
    h = p@n; lo, hi = h < v, h >= v
    if not lo.any() or not hi.any(): return (p, None) if not hi.any() else (None, p)
    x = np.array([a+(b-a)*(v-ha)/(hb-ha) for a, ha in zip(p[lo], h[lo]) for b, hb in zip(p[hi], h[hi])]); return np.vstack([p[lo], x]), np.vstack([p[hi], x])
def opened(o):
    if not o: return
    for part_, (cuts, dy, cx, out, inner, gx) in OPEN.items():
        for k, q in (('', 1),) if part_ in ('torso', 'waist') else (('L', 1), ('R', -1)):
            n = part_+k; new = []; mid = not k
            def planes(m):      # 가운데 부위는 좌우가 대칭으로 꺾이도록 조각이 있는 쪽의 기울기를 쓴다
                g = (1 if m[0] >= 0 else -1) if mid else q; return [(np.array([-sx*g, 1., -sz]), y-sx*g*cx*q) for y, sx, sz in cuts]
            for col, p in kit.PRIMS[n]:
                p = np.asarray(p, float); c = p.mean(0); PL = planes(c); cell = lambda r: sum(r@u >= v for u, v in PL)
                if col == 'R': continue      # 유니콘 모드의 가는 붉은 선은 벌어진 틈으로 바뀐다
                if col not in ARMOR or np.ptp(p, axis=0).max() < .8: new.append((col, p+[0, dy[cell(c)]*o, 0])); continue
                fr = (p-c)*[inner, .97, inner]+c; fr[:, 1] += [dy[cell(r)]*o for r in fr]; new.append(('R', fr)); bits = [p]
                if mid and abs(c[0]) < .05 and np.ptp(p[:, 0]) > 1.6: bits = [t for t in cut(p, np.array([1., 0, 0]), 0) if t is not None]      # 가운데 판은 좌우로 가른다
                elif gx and not mid and np.ptp(p[:, 0]) > 1.2: bits = [t for t in cut(p, np.array([1., 0, 0]), cx*q) if t is not None]
                for u in range(len(cuts)):
                    nb = []
                    for b in bits: uu, vv = planes(b.mean(0))[u]; nb += [t for t in cut(b, uu, vv) if t is not None and np.ptp(t[:, 1]) > .06]
                    bits = nb
                for t in bits:
                    m = t.mean(0); d = np.array([m[0]-cx*q, 0, m[2]]); l = np.hypot(d[0], d[2]); d = d/l*min(1, l/.35) if l > 1e-6 else d*0; pl = planes(m); e = sum(m@u >= v for u, v in pl); new.append((col, t+(d*out+[np.sign(d[0])*gx, dy[e], 0])*o))
            kit.PRIMS[n] = new
def uni_head(o, c='w', horn='w', gold='y', mane=0):      # 유니콘: 고글 얼굴과 외뿔 / 디스트로이: 건담 얼굴과 갈라진 V 자 뿔
    kit.PRIMS.pop('head', None); lerp = lambda a, b: a+(b-a)*o
    if o < .5:
        head_m(c, vis='d', ear=c, mouth=c, vh=.34, vw=1.34, w=.9)
        H(c, [(x, y, z) for x in (.74, .97) for y, z in ((21.05, .3), (21.0, .95), (20.2, .2), (20.3, .8))], m=True)      # 볼 가드: 얼굴 양옆을 덮는 판
        S('Q', [(0, 21.27, 1.12), (0, 21.13, 1.12), (0.46, 21.34, 1.1), (0.46, 21.19, 1.1), (0.72, 21.36, 0.63), (0.72, 21.22, 0.63), (0, 21.27, 1.07), (0, 21.13, 1.07), (0.46, 21.34, 1.05), (0.46, 21.19, 1.05), (0.72, 21.36, 0.58), (0.72, 21.22, 0.58)]);      # 고글: 얇고 평평한 가로 띠, 가운데가 조금 내려간다
        S(c, [(.24, 21.4, 1.14), (.2, 22.05, .8), (.14, 22.3, -.3), (.18, 21.6, -1.1)])
    else:
        head_g(c, fins=(), fc=gold, crest='R', chin=c, ridge=.34, eye='d', cam='Q', ear=c); H('Q', [(0.13, 20.98, 1.2), (0.15, 21.08, 1.18), (0.4, 21.2, 1.02), (0.66, 21.33, 0.82), (0.61, 21.21, 0.86), (0.38, 21.09, 1.04), (0.13, 20.98, 1.15), (0.15, 21.08, 1.13), (0.4, 21.2, 0.97), (0.66, 21.33, 0.77), (0.61, 21.21, 0.81), (0.38, 21.09, 0.99)], m=True);      # 눈: 얇고 평평하며 바깥쪽이 위로 올라간 날카로운 쌍안
        S('R', [(.3, 22.42, .4), (.22, 22.5, -.6), (.2, 21.9, -1.15), (.25, 22.1, .8)]); tube('R', [(.96, 21.35, .5), (1.02, 20.3, .2)], .1, 1, 4, m=True); H('R', [(.5, 22.2, .3), (.95, 21.8, .2), (.95, 21.75, -.8), (.5, 22.15, -.8), (.6, 21.7, -.2)], m=True)
    kit.PRIMS['neck_'] = []; part('head'); C('R' if o >= .5 else 'f', (0, 19.2, -.1), .62, 1.5, n=8); kit.PRIMS.pop('neck_')
    fin(horn if o < .5 else gold, lerp(.07, 2.55), lerp(3.3, 2.4), 21.45, lerp(.34, .46), 1.2, lerp(.5, .55), x=lerp(.0, .1))
    if o: fin('R', lerp(.05, 2.2), lerp(2.8, 1.95), 21.36, .3, 1.12, .55, x=.04)
    if o >= .5: fin(gold, lerp(.2, 1.75), lerp(.4, .95), 21.2, .3, 1.25, .5)
    if mane and o >= .5: fin(gold, 1.0*o, 3.0*o, 21.6, .34, 1.1, .6); fin(gold, 2.0*o, 2.8*o, 21.5, .32, 1.05, .7)
    kit.PRIMS['head'] = [(c_, np.asarray(p, float) if np.asarray(p)[:, 1].max() < 20.05 else (np.asarray(p, float)-[0, 19.75, -.1])*1.3+[0, 19.75, -.1]) for c_, p in kit.PRIMS['head']]; M_['vul'] = (.7, 22.0, 1.6)      # 머리 크기: 유니콘 7등신, 디스트로이 8등신
def destroy(o, body, **k):
    body(); recol_ = dict(kit.PRIMS); opened(o); uni_head(o, **k)
    if not o: return
    part('torso'); C('R', (0, 15.2-.2*o, 0), 1.02, 1.5+.6*o, n=10); C('R', (0, 18.9, -.1), .95, 1.4, n=8); H('R', [(.3, 18.3+.1*o, 1.7), (2.4, 18.55, 1.05), (2.4, 17.85, 1.3), (.3, 17.6, 2.0), (1.2, 18, .4)], m=True)
    part('waist'); B('R', (0, 0), (13.2, 15.0+.3*o), (2.5, 1.9)); part('thigh', True); B('R', (1.9, 0), (8.4-.9*o, 10.9), (1.25, 1.35)); part('shin', True); B('R', (2.05, 0), (1.7-.45*o, 8.0), (1.25, 1.3)); part('uarm', True); B('R', (3.98, 0), (15.2, 17.8), (1.15, 1.2)); part('farm', True); B('R', (4.15, 0), (11.4-.4*o, 14.6), (1.15, 1.25))
    part('hood', True); H('w', [(5.3+.4*o, 20.2+.4*o, .75), (5.7+.7*o, 20.5+.9*o, .3), (5.9+.5*o, 18.9, .6), (5.5+.3*o, 17.7, .75), (5.7+.7*o, 20.4+.9*o, -.7), (5.5+.3*o, 17.7, -.75), (5.2+.3*o, 19.5, -.8)]); H('R', [(5.1+.3*o, 19.8+.2*o, .6), (5.35+.35*o, 19.8+.2*o, .55), (5.35+.35*o, 18.0, .5), (5.1+.3*o, 18.0, -.6), (5.35+.35*o, 19.8+.2*o, -.6)])
    part('torso'); tube('w', [(1.9, 19.6, -2.6), (1.9+1.5*o, 23.6+.2*o, -3.4)], .24, 1, 6, m=True); C('d', (1.9+1.45*o, 23.4+.2*o, -3.3), .3, .4, n=8, m=True)
# 파츠가 차례로 열린다: 발·정강이 -> 허벅지·허리 -> 팔·무기 -> 어깨·몸통 -> 머리. 중간 모델마다 묶음별 열린 정도를 섞는다
SEQ = (('footL', 'footR', 'shinL', 'shinR'), ('thighL', 'thighR', 'waist'), ('farmL', 'farmR', 'uarmL', 'uarmR', 'shield', 'rifle', 'bazooka', 'saber', 'blade'), ('hoodL', 'hoodR', 'torso', 'jet', 'wingL', 'wingR'), ('head',))
NSTG = 12      # 중간 모델 수 (ms_engine.py NS_, bedrock_main.js STEP 과 같이): 많을수록 부드럽게 벌어진다
def seq_o(T): return [min(1., max(0., (T-g*.15)/.4)) for g in range(len(SEQ)-1)]+[0.]      # 머리(뿔)는 중간 단계에서 닫혀 있다가 완성될 때 한 번에 촥 열린다
def mixed(f, T, b):      # 아직 열리지 않은 묶음은 원래 기체(유니콘 모드) 모델 그대로: 덜 열린 디스트로이 모델은 안쪽 프레임이 드러난다
    os_ = seq_o(T); runs = {}
    for o in sorted(set(os_)): kit.PRIMS.clear(); M_.clear(); (base(b) if o == 0 else f(o)); runs[o] = (dict(kit.PRIMS), dict(M_))
    grp = {p: g for g, ps in enumerate(SEQ) for p in ps}; P_, M0 = runs[os_[3]]; out = {}
    for o, (pr, _) in runs.items():
        for k, v in pr.items():
            if os_[grp.get(k, 3)] == o: out[k] = v
    kit.PRIMS.clear(); kit.PRIMS.update(out); M_.clear(); M_.update(M0)
def stages(f, b):
    Ts = [s/(NSTG+1) for s in range(1, NSTG+1)]
    return {'tall': TALL, 'lift': LIFT, 'stage': [(round(sum(seq_o(T))/len(SEQ), 3), lambda T=T: mixed(f, T, b)) for T in Ts]}
def uni_d(o):
    U_ = mod('uc'); destroy(o, U_.uni_body, horn='w'); U_.uni_shield(o); U_.magnum(lens='E'); bazooka('f', c2='d'); melee(ln=9.6, r=.26)
form('unicorn', 'unicorn_destroy', '유니콘 건담 (디스트로이 모드)', 'RX-0 UNICORN GUNDAM DESTROY MODE', '디스트로이 모드', 'E=5AFFB0 Q=5AFFB0 P=FF6E8A', {1: '빔 톤파', 2: ('mega', '빔 매그넘'), 3: ('bz', '하이퍼 바주카'), 4: ('fist', 'NT-D 돌진'), 5: ('vulcan', '60mm 발칸')}, back='유니콘 모드', **stages(uni_d, 'unicorn'))(lambda: uni_d(1))
def ban_d(o):
    U_ = mod('uc'); destroy(o, U_.uni_body, horn='y', mane=1); part('torso'); S('y', [(1.4, 20.1, .9), (1.3, 19.4, 1.6), (.3, 18.5, 2.2), (1.0, 19.9, .2)])
    part('farm', True); g = .3*o; H('b', [(x+g, y, z) for x, y, z in ((5.4, 15.8, 1.4), (5.4, 15.8, -1.4), (6.7, 15.0, 1.2), (6.7, 15.0, -1.2), (6.9, 12.0, 1.3), (6.9, 12.0, -1.3), (5.2, 11.2, 1.2), (5.2, 11.2, -1.2))]); B('R', (6.85+g, 0), (12.4, 14.8), (.3, .7)); [cone('s', (6.0+g, 11.6, z), (6.5+g, 8.2, z*(1.1+.5*o)), .32, 5) for z in (-.9, 0, .9)]
    U_.magnum(lens='E'); melee('saber', ln=9.6, r=.26)
form('banshee', 'banshee_destroy', '밴시 (디스트로이 모드)', 'RX-0 UNICORN GUNDAM 02 BANSHEE DESTROY MODE', '디스트로이 모드', 'R=FFC234 E=FFE24A Q=FFE24A P=FFD25A', {1: ('melee', '빔 톤파'), 2: ('mega', '빔 매그넘'), 3: ('mega', '암드 아머 BS'), 4: ('fist', '암드 아머 VN 전개'), 5: ('vulcan', '60mm 발칸')}, back='유니콘 모드', **stages(ban_d, 'banshee'))(lambda: ban_d(1))

# ---------- 미래세기 ----------
@form('god_gundam', 'god_gundam_hyper', '갓 건담 (하이퍼 모드)', 'GF13-017NJII GOD GUNDAM HYPER MODE', '하이퍼 모드', 'w=F4D27A b=B8862A r=D8562E y=FFE27A E=FFF2A0 P=FFB84A', {1: '갓 슬래시 타이푼', 2: ('gat', '머신 캐논', {'src': 'chest'}), 3: ('fist', '석파천경권'), 4: ('sat', '석파러브러브천경권', {'src': 'chest'}), 5: ('vulcan', '발칸')}, back='노멀 모드')
def _():
    base('god_gundam'); part('torso'); C('y', (0, 17.7, 2.25), .95, .35, 'z', n=12); C('E', (0, 17.7, 2.45), .72, .3, 'z', n=12); H('y', [(1.0, 18.9, 1.9), (2.9, 19.9, 1.5), (3.0, 18.7, 1.8), (1.2, 17.6, 2.3), (2, 18.8, 1.2)], m=True); H('E', [(1.1, 18.5, 2.05), (2.6, 19.2, 1.75), (2.5, 18.7, 1.9), (1.3, 17.9, 2.25), (1.9, 18.5, 1.5)], m=True)
    part('hood', True); H('w', [(5.6, 21.6, .9), (7.6, 23.0, .5), (7.8, 21.2, .7), (6.2, 19.4, 1.2), (5.6, 21.6, -.9), (7.6, 23.0, -.5), (6.2, 19.4, -1.2)]); H('E', [(5.4, 21.2, .6), (6.9, 22.0, .4), (6.6, 20.8, .6), (5.4, 20.2, .8), (5.4, 21.2, -.6), (6.6, 20.8, -.6)]); part('farm', True); C('E', (4.3, 11.9, 0), .75, .3, n=10)
    halo('F', 5.6, -4.7, 18.8, .55, 16, 12, 'y'); drop('wingL', 'wingR'); feather(5, 9.8, 74, -58, 'w', c2='r', w=1.5, l1=8.4); melee('katana', 9.6, c='b', b='P')
@form('shining_gundam', 'shining_gundam_super', '샤이닝 건담 (슈퍼 모드)', 'GF13-017NJ SHINING GUNDAM SUPER MODE', '슈퍼 모드', 'w=F2E2A0 b=C89A34 r=D8562E y=FFE27A E=8AFFB8 P=8AFFB0', {1: '샤이닝 핑거 소드', 2: ('rapid', '샤이닝 샷', {'src': 'arm'}), 3: ('fist', '초급 샤이닝 핑거'), 4: ('sat', '샤이닝 핑거 방출', {'src': 'hand'}), 5: ('vulcan', '발칸')}, back='노멀 모드')
def _():
    base('shining_gundam'); part('head'); fin('y', 2.7, 1.5, 21.2, .4, 1.1, .6); H('y', [(1.0, 21.6, .3), (1.9, 22.6, -.4), (1.7, 21.0, -.2), (1.1, 20.4, .3), (1.3, 21.2, -1.0)], m=True); B('E', (0, 1.32), (20.2, 20.5), (.8, .1))
    part('torso'); C('E', (0, 17.55, 2.4), .62, .3, 'z', n=12); H('E', [(1.0, 18.8, 1.7), (2.5, 19.3, 1.3), (2.5, 18.8, 1.45), (1.0, 18.2, 1.95), (1.8, 18.7, 1.1)], m=True); part('hood', True); H('w', [(5.0, 22.4, .8), (7.4, 24.4, .3), (7.6, 22.4, .5), (6.0, 20.2, 1.1), (5.0, 22.4, -.8), (7.4, 24.2, -.3), (6.0, 20.2, -1.1)]); H('E', [(4.6, 21.6, .9), (6.4, 21.4, .8), (6.2, 20.6, 1.0), (4.6, 20.8, 1.1), (5.4, 21, -.6)])
    part('farm', True); H('b', [(5.2, 15.4, .8), (6.6, 16.4, .4), (6.4, 13.4, .6), (5.3, 12.4, .8), (6.6, 16.2, -.6), (5.3, 12.4, -.8), (5.2, 15.4, -.8)]); C('E', (4.3, 11.7, 0), .8, .4, n=10); part('shin', True); H('r', [(3.0, 7.8, -.2), (4.8, 8.8, -1.4), (4.4, 5.6, -1.0), (3.0, 4.8, -.4), (3.6, 7, -1.6)]); B('E', (2.05, 1.7), (4.4, 5.2), (1.0, .3)); melee(b='P', ln=13, r=.42)
@form('nobel_gundam', 'nobel_gundam_berserker', '노벨 건담 (버서커 모드)', 'GF13-050NSW NOBEL GUNDAM BERSERKER MODE', '버서커 모드', 'w=F2C2CC b=4A2A62 r=E22A5A y=FF9A2E E=FF4A5A P=FF4A8A', {1: ('whip', '빔 리본 난무'), 2: ('beam', '빔 훌라후프', {'src': 'hand'}), 3: ('fist', '버서커 러시'), 4: ('fist', '광란의 발차기'), 5: ('vulcan', '발칸')}, back='노멀 모드')
def _():
    base('nobel_gundam'); kit.PRIMS['torso'] = [(c, q) for c, q in kit.PRIMS['torso'] if not (c == 'y' and np.asarray(q)[:, 2].min() < -2.5)]; feather(6, 9.0, 58, -40, 'y', c2='F', w=1.7, l1=11.5, o=(.9, 20.2, -2.0), start=.2, dz=-.22, t=.24)
    part('head'); H('F', [(.5, 22.4, -.4), (1.5, 24.2, -1.2), (1.4, 22.0, -1.4), (.6, 21.8, -1.6)], m=True); H('F', [(1.2, 21.8, -.6), (2.8, 22.8, -1.8), (2.2, 20.8, -1.6), (1.2, 20.6, -1.0)], m=True); part('torso'); C('E', (0, 18.1, 2.15), .55, .3, 'z', n=10)
@form('master_gundam', 'master_gundam_normal', '마스터 건담 (노멀 모드)', 'GF13-001NHII MASTER GUNDAM NORMAL MODE', '노멀 모드 (망토)', '', {1: ('whip', '마스터 클로스'), 2: ('fist', '망토 회전 돌진'), 3: ('missile', '다크니스 쇼트')}, back='마스터 모드')
def _():
    base('master_gundam'); drop('wingL', 'wingR'); part('torso'); [H('r', [(q*2.9, 20.3, z) for z in (1.2, 1.7)]+[(q*.12, 19.0, z) for z in (2.3, 2.7)]+[(q*.15, 12.6, z) for z in (3.1, 3.5)]+[(q*4.6, 13.2, z) for z in (1.5, 2.0)]) for q in (-1, 1)]; [H('y', [(q*.8, 17.6, 2.75), (q*2.8, 18.6, 2.1), (q*2.8, 18.1, 2.25), (q*.8, 17.0, 2.9), (q*1.8, 17.9, 1.9)]) for q in (-1, 1)]
    part('hood', True); H('r', [(3.2, 20.6, 1.6), (5.4, 20.2, 1.2), (6.0, 18.6, 1.4), (5.6, 12.6, 1.9), (3.4, 12.8, 2.3), (3.0, 18.6, 1.9)]); H('r', [(5.4, 20.2, 1.2), (6.0, 18.6, 1.4), (5.6, 12.6, 1.9), (6.4, 13.0, -1.6), (6.2, 18.6, -1.8), (5.4, 20.2, -1.6)]); H('r', [(5.6, 20.0, -1.6), (6.3, 13.0, -1.8), (2.6, 12.4, -3.2), (2.0, 19.8, -3.0), (4, 16, -3.4)]); H('b', [(4.6, 20.2, 1.35), (5.0, 20.0, 1.35), (4.8, 14.2, 2.35), (4.3, 14.6, 2.4), (4.6, 17, 1.4)]); H('y', [(3.6, 16.4, 2.25), (5.4, 17.4, 1.75), (5.4, 16.9, 1.8), (3.6, 15.8, 2.35), (4.6, 16.6, 1.5)])
    part('torso'); H('r', [(0, 20.0, -3.7), (3.0, 20.4, -2.6), (3.6, 13.0, -3.0), (0, 12.6, -4.6), (0, 19.8, -4.3), (3.0, 20.0, -2.9)], m=True); H('y', [(.8, 17.4, -4.5), (2.6, 18.4, -3.4), (2.6, 17.9, -3.5), (.8, 16.8, -4.6), (1.8, 17.6, -3.2)], m=True)
    part('waist'); [H('r', [(q*.15, 13.2, z) for z in (3.0, 3.4)]+[(q*.4, 5.4, z) for z in (3.0, 3.3)]+[(q*2.4, 3.6, z) for z in (2.8, 3.1)]+[(q*5.2, 5.2, z) for z in (1.8, 2.2)]+[(q*4.7, 13.4, z) for z in (1.4, 1.9)]) for q in (-1, 1)]; H('r', [(5.2, 13.4, 1.6), (6.0, 13.2, -1.6), (6.4, 5.0, -1.8), (5.6, 5.0, 1.9)]+[(5.0, 13.4, 1.4), (5.3, 5.0, 1.6)], m=True); H('r', [(0, 14.0, -3.0), (5.8, 13.4, -1.7), (6.2, 5.0, -1.9), (3.0, 3.6, -3.4), (0, 5.0, -3.8), (0, 14, -3.4), (0, 5, -3.4)], m=True); [H('y', [(q*.9, 10.6, 3.35), (q*3.6, 11.8, 2.7), (q*3.6, 11.2, 2.75), (q*.9, 9.9, 3.42), (q*2.2, 10.8, 2.5)]) for q in (-1, 1)]; H('b', [(2.3, 12.6, 2.9), (2.8, 12.6, 2.8), (2.7, 7.0, 3.05), (2.4, 7.0, 3.1), (2.5, 10, 2.4)], m=True)
@form('devil_gundam', 'devil_gundam_final', '데빌 건담 (최종 형태)', 'JDG-00X DEVIL GUNDAM FINAL FORM', '최종 진화', 'w=C8D4CC k=2E2438 E=FF5A3A P=FF6A3A', {1: ('fist', '건담 헤드 물어뜯기'), 2: ('beam3', '확산 빔'), 3: ('sat', '초거대 빔포', {'src': 'chest'}), 4: ('whip', '데빌 촉수 무리'), 5: ('mega', '숄더 빔 캐논', {'src': 'hood'})}, back='원래 형태')
def _():
    base('devil_gundam'); part('head'); fin('y', 2.8, 2.6, 21.2, .4, 1.1, 1.0); part('torso'); C('y', (0, 16.9, 2.7), 1.3, .5, 'z', n=12); C('E', (0, 16.9, 3.0), 1.0, .3, 'z', n=12); [tube('k', [(1.6, 19.0, -2.4), (3.4, 23.4, -4.6), (6.6, 25.4, -3.4), (7.6, 23.4, -1.0)], .42, .95, 6, m=True)]; H('w', [(7.0, 24.0, -1.0), (8.4, 24.0, -1.0), (8.2, 22.0, .8), (7.2, 22.0, .8), (7.0, 22.6, -1.2), (8.4, 22.6, -1.2)], m=True); H('E', [(7.3, 23.2, .1), (8.1, 23.2, .1), (8.1, 22.8, .5), (7.3, 22.8, .5), (7.7, 23, -.4)], m=True)
    part('hood', True); [cone('y', a, b, .8, 7, r2=.05) for a, b in (((5.4, 22.8, -.6), (7.0, 27.4, -1.4)), ((7.4, 21.0, -.4), (11.0, 22.6, -.6)), ((7.2, 19.0, 0), (10.4, 17.2, .4)))]; part('waist'); [tube('k', [(2.0*q, 13.6, -1.4), (3.8*q, 10.4, -4.0), (5.6*q, 5.4, -4.6), (5.0*q, 2.4, -2.6)], .55, .95, 6) for q in (-1, 1)]; [tube('r', [(1.0*q, 13.6, -1.8), (1.8*q, 9.6, -5.6), (2.6*q, 4.6, -7.0)], .5, .95, 6) for q in (-1, 1)]; [cone('y', (2.6*q, 4.8, -7.0), (3.0*q, 1.8, -7.6), .7, 6) for q in (-1, 1)]; part('farm', True); [cone('y', (5.2, 14.4-k*1.2, 0), (7.6-k*.4, 15.4-k*1.2, 0), .5, 6) for k in range(3)]

# ---------- 서기 ----------
@form('virtue', 'nadleeh', '건담 나드레', 'GN-004 GUNDAM NADLEEH', '장갑 분리 (나드레)', 'w=E8E8EC b=E8E8EC r=C8283A k=4A3A6A', {1: 'GN 빔 사벨', 2: ('beam3', 'GN 빔 라이플'), 3: ('fist', '트라이얼 시스템'), 5: ('vulcan', 'GN 캐논', {'src': 'arm'})}, back='장갑 결합 (버체)')
def _():
    A = mod('ad'); A.ohead('w'); part('head'); [tube('r', [(x, 21.8, -1.0-.1*(k % 2)), (x*1.35, 20.0, -2.4), (x*1.5, 16.6, -3.0-.2*(k % 2)), (x*1.4, 12.4-.8*(k % 3), -2.9)], .24, .98, 5) for k, x in enumerate((-1.3, -.85, -.42, 0, .42, .85, 1.3))]; H('r', [(1.1, 21.9, .1), (1.6, 21.0, 0), (1.7, 17.4, .4), (1.2, 16.6, .5), (1.0, 20.0, -.9), (1.5, 17.6, -.4)], m=True)
    chest_v('w', vent=None, cock=None, belly='w', col='w', w=.92, d=.95); part('torso'); C('w', (0, 18.2, 1.7), .85, .5, 'z', n=12); C('G', (0, 18.2, 1.95), .58, .15, 'z', n=12); H('k', [(1.2, 18.9, 1.4), (2.3, 19.0, 1.1), (2.2, 17.8, 1.5), (1.3, 17.5, 1.85), (1.8, 18.3, .9)], m=True); skirt('w', cod=None, sq=None, style='v', ln=.75, w=.92); part('waist'); H('r', [(-.45, 14.2, 1.7), (.45, 14.2, 1.7), (.3, 12.2, 2.3), (-.3, 12.2, 2.3), (0, 13.2, 1.0)]); shoulder('s', 'w', w=1.05, h=1.05); arm('w', 'w', 'v', hc='f', w=.9, lw=.92); A.lens(5.0, 13.6, .5); A.slimleg('w'); A.kneelens(); A.drive('s', .8, 17.6, -2.0); rifle('f', 9.0, 'b', c2='s'); melee('saber', c='w')
@form('seravee', 'seraphim', '세라핌 건담', 'GN-009 SERAPHIM GUNDAM', '분리 (세라핌)', 'w=343A40 b=22262C r=CC2848 y=E6B93A k=E0E2E8 s=E0E2E8', {1: 'GN 빔 사벨', 2: ('beam3', 'GN 캐논', {'src': 'back'}), 3: ('sat', '트라이얼 필드', {'src': 'chest'}), 4: ('fist', '핸드 캐논 돌진'), 5: ('vulcan', 'GN 발칸', {'src': 'arm'})}, back='결합 (세라비)')
def _():
    A = mod('ad'); head_g('w', fins=((2.0, 1.7, 21.4, .4),), fc='y', crest='r', chin='r', top='w', ear='w', mask='k'); chest_v('w', vent=None, cock=None, belly='b', col='k', c2='b', w=.95); part('torso'); H('r', [(-.6, 19.0, 1.7), (.6, 19.0, 1.7), (.4, 16.2, 2.4), (-.4, 16.2, 2.4), (0, 17.4, 1.2)]); C('k', (0, 18.4, 1.9), .7, .4, 'z', n=12); C('G', (0, 18.4, 2.12), .48, .15, 'z', n=12); H('k', [(1.4, 19.1, 1.3), (2.5, 19.2, 1.0), (2.4, 18.6, 1.3), (1.5, 18.3, 1.7), (2, 18.8, .8)], m=True)
    skirt('w', cod='k', sq=None, style='v', ln=.8, w=.95); shoulder('b', 'w', w=1.1, h=1.05); part('hood', True); H('w', [(5.2, 19.8, .9), (6.4, 19.4, .7), (6.6, 14.4, .6), (5.9, 13.4, .7), (6.4, 19.2, -.9), (5.9, 13.6, -.8), (5.2, 19.6, -.9)]); H('k', [(6.45, 18.6, .3), (6.62, 18.4, .3), (6.72, 15.0, .25), (6.5, 14.8, -.3), (6.6, 18.4, -.4)]); arm('w', 'w', 'b', hc='f', cuff='k'); leg('w', 'w', 'v', knee='w', foot='w', ft='v', ankle='k', w=1.0, fw=1.25); part('shin', True); H('k', [(2.0, 6.4, 1.5), (2.5, 6.2, 1.35), (2.4, 4.4, 1.3), (1.8, 4.2, 1.3), (2.1, 5, .9)]); A.drive('s', .8, 17.8, -2.0); back('b', 's', noz=()); part('torso'); [tube('w', [(1.8, 18.6, -2.0), (2.8, 22.6, -2.6)], .42, .9, 6, m=True)]; melee('saber', c='w')
@form('oo_raiser', 'oo_raiser_split', '더블오 건담 (오라이저 분리)', 'GN-0000 00 GUNDAM', '오라이저 분리', '', {1: 'GN 소드 II', 2: ('rapid', 'GN 소드 II 라이플 모드'), 3: ('mega', 'GN 빔 사벨 난무', {'src': 'hand'}), 4: ('missile', '오라이저 지원 사격', {'src': 'back'}), 5: ('vulcan', 'GN 발칸', {'src': 'arm'})}, back='오라이저 결합')
def _():      # 떨어진 오라이저는 머리 위에서 따라온다
    A = mod('ad'); base('oo_raiser'); W_ = {k: kit.PRIMS[k] for k in ('wingL', 'wingR')}; drop('wingL', 'wingR', 'torso'); A.gnchest(); back('b', 'b', c2='k', noz=((.9, 16.4),)); R_ = rotm(90); part('torso')
    for k, q in (('wingL', 1), ('wingR', -1)): kit.PRIMS[k] = [(c, (np.asarray(p, float)-[q*1.2, 17.8, -2.4])*[.62, .62, .8]@R_.T+[q*1.0, 27.0, -4.5]) for c, p in W_[k]]
    part('wing', True); H('w', [(0, 27.6, 1.8), (1.4, 27.4, -1.0), (1.8, 27.4, -8.0), (0, 28.2, -4.0), (0, 26.4, -8.0), (0, 26.2, -1.0), (1.4, 26.6, -4)]); H('b', [(0, 27.7, 1.6), (.7, 27.5, 0), (0, 26.6, 4.6), (0, 26.4, .5)]); C('G', (0, 27.0, -8.2), .6, .4, 'z', n=10)
@form('raphael', 'raphael_split', '라파엘 건담 (세라비 II 분리)', 'CB-002 RAPHAEL GUNDAM', '세라비 II 분리', '', {1: 'GN 빔 사벨', 2: ('beam', 'GN 빔 라이플'), 3: ('sat', '세라비 II 지원 포격', {'src': 'back'}), 4: ('fist', 'GN 빅 클로'), 5: ('vulcan', 'GN 발칸', {'src': 'arm'})}, back='세라비 II 결합')
def _():      # 떨어진 세라비 II 는 등 뒤 양옆에 떠 있다
    base('raphael'); drop('funnel0', 'funnel1', 'funnel2', 'funnel3', 'funnel4', 'funnel5'); kit.PRIMS['torso'] = [(c, q) for c, q in kit.PRIMS['torso'] if not (np.asarray(q)[:, 1].max() > 20.3 and np.asarray(q)[:, 2].min() < -1.4)]
    for k, q in (('wingL', 1), ('wingR', -1)): kit.PRIMS[k] = [(c, np.asarray(p, float)*[.9, .9, .9]+[q*2.6, 2.4, -4.6]) for c, p in kit.PRIMS[k]]
    M_['jet'] = [(.9, 16.4, -2.4, .42, 3.8)]; part('torso'); C('w', (0, 18.0, -2.2), 1.0, .9, 'z', n=12); C('G', (0, 18.0, -2.7), .6, .2, 'z', n=12)
