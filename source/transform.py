# 변신: 변신 기체 목록과 형태별 자세. 인간형 -> 탈것 형태를 관절 공간에서 이어 4단계 동작으로 만든다
# 몸통이 엎드리면(_body 기울기) 몸통 좌표의 +y 가 앞, +z 가 아래, -z 가 위가 된다
import numpy as np, model as M
TF = {**dict.fromkeys('ae_zephyr ae_halcyon ae_arrowhead ae_corsair ae_swift'.split(), 'jet'), **dict.fromkeys('ae_kestrel ae_gyre ae_stratos'.split(), 'pod'),
      **dict.fromkeys('vg_anvil vg_longbarrow vg_bulwark vg_derrick vg_gantry vg_quarry vg_foundling vg_colossus'.split(), 'tank'),
      **dict.fromkeys('th_abyssal th_mantara th_orcan th_leviath th_eelion th_krakenor'.split(), 'sub'),
      **dict.fromkeys('kr_scorpio kr_lupine kr_gecko kr_champion'.split(), 'beast'), **dict.fromkeys('kr_minotaur kr_jackal kr_rhino'.split(), 'brute'),      # brute: 손톱이 없어 앞몸을 더 낮춘 맹수
      # 원작에서 변신하는 기체
      **dict.fromkeys('zeta zz wing_gundam wing_zero epyon airmaster ashtaron_hc heavens_sword aegis kyrios arios union_flag flag_custom2 brave age2_normal age2_double_bullet age2_dark_hound gafran baqto zedas zeydra mack_knife rising_freedom penelope xi_gundam'.split(), 'jet'),
      'airmaster_burst': 'pod', 'ashtaron': 'pod', 'mermaid_gundam': 'sub', 'flauros': 'cannon',
      # 변형 기체 자료집(2026-12-21)으로 더한 기체
      **dict.fromkeys('g_arcane elf_bullock aries'.split(), 'jet'), 'wing_zero_ew': 'neobird', 'muttowoooo': 'ma', 'flat': 'entry', 'kapool': 'capsule', 'eagail': 'raptor', 'kimaris_trooper': 'trooper', 'walter_gundam': 'ball',
      'turn_x': 'sp_x', 'force_impulse': 'sp_i', 'legilis': 'sp_l', **dict.fromkeys('age3_normal age3_orbital'.split(), 'sp_a'), 'age3_fortress': 'sp_f'}      # sp_: 몸을 나눠 나는 분리 형태      # pod: 어깨 포가 앞을 보게 눕힌다
NAME = dict(jet='비행', pod='비행', tank='전차', sub='잠항', beast='맹수', brute='맹수', cannon='포격', neobird='네오 버드', ma='MA', entry='재돌입', capsule='잠항', raptor='고속 보행', trooper='트루퍼', ball='방어 구형', sp_x='분리 전투', sp_i='플라이어 분리', sp_l='코어 분리', sp_a='코어 파이터 분리', sp_f='코어 파이터 분리')
SPEED = dict(jet=(1.9, 1.05), pod=(1.9, 1.05), tank=(1.2, .6), sub=(.8, .45), beast=(1.6, .8), brute=(1.5, .75), cannon=(1.3, .65), neobird=(2.2, 1.2), ma=(1.8, 1.), entry=(1.8, .95), capsule=(.9, .5), raptor=(1.7, .85), trooper=(2., 1.), ball=(1.1, .55), sp_x=(1.6, .85), sp_i=(1.9, 1.), sp_l=(2., 1.1), sp_a=(1.9, 1.), sp_f=(1.7, .9))      # 부스트, 보통 (블록/틱)
WATER = (1.7, .95)      # 잠항 형태가 물속에 있을 때
FLY = ('jet', 'pod', 'sub', 'neobird', 'ma', 'entry', 'capsule', 'sp_x', 'sp_i', 'sp_l', 'sp_a', 'sp_f')
MEL = dict(p='torso', at=(1.6, 20.0, -3.9), r=(172, 0, 0))      # 격투기 거치: 등 위, 꼬리 쪽을 향해
HID = dict(hide=True)
def pair(**kw):      # 왼쪽 기준 값 -> 좌우 대칭
    o = {}
    for n, q in kw.items():
        for s, k in ((1, 'L'), (-1, 'R')):
            e = {}
            if 'r' in q: x, y, z = q['r']; e['r'] = (x, y*s, z*s)
            if 'at' in q: x, y, z = q['at']; e['at'] = (x*s, y, z)
            o[n+k] = e
    return o
def guns(rifle, baz, shield): return dict(rifle=rifle, bazooka=baz, shield=shield, saber=dict(HID), blade=dict(HID), jet=dict(HID))
def ground(p, lean, lift=0):      # 발바닥이 땅에 닿는 높이로
    p = dict(p); p['_body'] = (0, lean); p['_body'] = (lift-M.lowest(p), lean); return p
def fun(y=15.5, r=-90, k=1.):     # 비행체: 등에 나란히 (앞을 향해)
    return {f'funnel{i}': dict(at=((1 if i < 3 else -1)*(1.0+.9*(i % 3)), y-.6*(i % 3), -3.4), r=(r+90-12, 0, (1 if i < 3 else -1)*-(6+6*(i % 3)))) for i in range(6)}
def jet(leg=0, lean=84, dy=1.0, hood=(0, 0, 14)):
    return {'_body': (dy, lean), 'head': dict(at=(0, 18.6, .2), r=(-62, 0, 0)), **fun(),
            **pair(hood=dict(r=hood), uarm=dict(at=(3.5, 18.1, .3), r=(6, 0, 5)), farm=dict(r=(-8, 0, 0)), wing=dict(r=(-4, 0, -10)),
                   thigh=dict(at=(1.7, 12.6, 1.9), r=(-162+leg, 0, 4)), shin=dict(r=(160-leg, 0, 0)), foot=dict(r=(74, 0, 0))),
            **guns(dict(p='torso', at=(0, 14.5, 5.2), r=(-90, 0, 0)), dict(p='torso', at=(2.6, 15.4, -4.2), r=(-90, 0, 0)), dict(p='torso', at=(0, 17.4, 4.0), r=(0, -90, 0)))}
def sub(kick=0, dy=1.0):
    return {'_body': (dy, 86), 'head': dict(at=(0, 19.2, .2), r=(-66, 0, 0)), **fun(),
            **pair(hood=dict(r=(0, 0, -8)), uarm=dict(r=(14, 0, 4)), farm=dict(r=(-14, 0, 0)), wing=dict(r=(0, 0, -6)), thigh=dict(r=(2, 0, -5)), shin=dict(r=(4, 0, 0)), foot=dict(r=(52, 0, 0))),
            **{f'{n}{k}': dict(r=(a+s*kick*b, 0, z*s)) for n, a, z, b in (('thigh', 2, -5, 1), ('foot', 52, 0, -1.2)) for k, s in (('L', 1), ('R', -1))},
            **guns(dict(p='torso', at=(0, 14.0, 2.6), r=(-90, 0, 0)), dict(p='torso', at=(2.6, 15.4, -4.2), r=(-90, 0, 0)), dict(p='torso', at=(0, 17.4, 3.4), r=(0, -90, 0)))}
def tank(q=0):
    return ground({'head': dict(at=(0, 19.1, 0), r=(-12-q, 0, 0)), **fun(16.5, -90), **pair(hood=dict(r=(-10, 0, 0)), uarm=dict(r=(-88+q, 0, -3)), farm=dict(r=(-14, 0, 0)), wing=dict(r=(0, 0, -6)),
                   thigh=dict(at=(1.9, 12.2, 0), r=(-102, 0, 8)), shin=dict(at=(3.5, 8.6, 0), r=(180, 0, 0)), foot=dict(r=(-90, 0, -8))),
            **guns(dict(r=(90, 0, 0)), dict(p='torso', at=(-2.6, 21.2, -.6), r=(-12, 0, 0)), dict(r=(0, 0, 0)))}, 12)
def beast(h=(-44, 46), hf=0, f=(-98, 28), ff=0, lean=82, lift=0, low=0, hood=(-20, 0, 4)):      # h: 뒷다리(허벅지, 정강이) 세계 각도, f: 앞다리(위팔, 아래팔), hf/ff: 좌우 엇갈림
    lean += low; f = (f[0]-low, f[1])
    o = {'head': dict(at=(0, 20.0, -.5), r=(-lean+14, 0, 0)), **fun(), **pair(hood=dict(r=hood), wing=dict(r=(-14, 0, -14))),
         **guns(dict(p='torso', at=(-1.7, 14.6, -3.2), r=(-90, 0, 0)), dict(p='torso', at=(2.4, 14.8, -4.4), r=(-90, 0, 0)), dict(p='torso', at=(0, 16.4, -4.0), r=(0, 90, 0)))}
    for k, s in (('L', 1), ('R', -1)):
        t, sh = h[0]+s*hf, h[1]+s*hf*.4; u, a = f[0]+s*ff, f[1]-s*ff*.3
        o['thigh'+k] = dict(r=(t-lean, 0, 6*s)); o['shin'+k] = dict(r=(sh-t, 0, 0)); o['foot'+k] = dict(r=(-sh, 0, -6*s)); o['uarm'+k] = dict(r=(u, 0, 5*s)); o['farm'+k] = dict(r=(a, 0, 0))
    return ground(o, lean, lift)
def wing_(p, r, at=None): p = dict(p); p.update(pair(wing=dict(r=r, **(dict(at=at) if at else {})))); return p
def capsule(k=0, dy=1.0):      # 팔다리를 몸에 붙인 잠수 자세
    p = sub(k, dy); p.update(pair(hood=dict(r=(-20, 0, 6)), uarm=dict(r=(-168, 0, -6)), farm=dict(r=(-4, 0, 0)), thigh=dict(at=(1.6, 13.4, .4), r=(-24, 0, 4)), shin=dict(r=(42, 0, 0)))); p.update({f'foot{q}': dict(r=(34+s*k, 0, 0)) for q, s in (('L', 1), ('R', -1))}); return p
def entry(dy=1.0, lean=84):      # 다리와 팔을 접어 등을 아래로 숨긴 재돌입 자세
    return {'_body': (dy, lean), 'head': dict(at=(0, 18.9, 0), r=(-66, 0, 0)), **fun(), **pair(hood=dict(r=(0, 0, -30)), uarm=dict(r=(-24, 0, 8)), farm=dict(r=(-130, 0, 0)), wing=dict(r=(0, 0, -10)), thigh=dict(at=(1.7, 13.0, .6), r=(-118, 0, 5)), shin=dict(r=(150, 0, 0)), foot=dict(r=(60, 0, 0))),
            **guns(dict(p='torso', at=(0, 14.5, 5.2), r=(-90, 0, 0)), dict(p='torso', at=(2.6, 15.4, -4.2), r=(-90, 0, 0)), dict(p='torso', at=(0, 17.4, 4.0), r=(0, -90, 0)))}
def ma(k=0, dy=1.0):      # 앞으로 기울여 집게 팔을 내민 모빌아머
    return {'_body': (dy, 58), 'head': dict(at=(0, 19.4, .2), r=(-50, 0, 0)), **fun(), **pair(hood=dict(r=(-20, 0, 10)), uarm=dict(r=(-138, 0, 14+k)), farm=dict(r=(-16, 0, -6)), wing=dict(r=(0, 0, -10)), thigh=dict(r=(16+k, 0, 14)), shin=dict(r=(38, 0, 0)), foot=dict(r=(50, 0, 0))),
            **guns(dict(p='torso', at=(0, 14.0, 4.2), r=(-64, 0, 0)), dict(p='torso', at=(2.6, 15.4, -4.2), r=(-70, 0, 0)), dict(p='torso', at=(0, 17.4, 4.0), r=(0, -90, 0)))}
def raptor(a=0, lift=0):      # 몸을 앞으로 숙이고 두 발로 달리는 공룡 자세
    o = {'head': dict(at=(0, 19.9, .3), r=(-62, 0, 0)), **fun(), **pair(hood=dict(r=(-10, 0, 0)), uarm=dict(r=(-44, 0, 10)), farm=dict(r=(-86, 0, 0)), wing=dict(r=(-10, 0, -10))), **guns(dict(p='torso', at=(-2.2, 14.8, -3.0), r=(-54, 0, 0)), dict(p='torso', at=(2.4, 14.8, -3.8), r=(-54, 0, 0)), dict(p='torso', at=(0, 16.4, -4.0), r=(0, 90, 0)))}
    for k, s in (('L', 1), ('R', -1)): t, sh = -62+s*a, 46+s*a*.5; o['thigh'+k] = dict(r=(t-72, 0, 6*s)); o['shin'+k] = dict(r=(sh-t, 0, 0)); o['foot'+k] = dict(r=(-sh, 0, -6*s))
    return ground(o, 72, lift)
def trooper(q=0, lift=1.6):      # 허리 위는 세우고 다리를 앞뒤로 펼친 켄타우로스 자세
    o = {'head': dict(r=(-6, 0, 0)), **M.LEFT['stand'], **M.RIGHT.get('mstand', M.RIGHT['stand']), **fun(16.5, -90), **pair(wing=dict(r=(-24, 0, 18)))}; o['shield'] = dict(r=(0, 0, 0)); o['saber'] = dict(r=(84, 0, 0)); o['blade'] = {}; o['rifle'] = dict(getattr(M, 'RACK_R', HID)); o['bazooka'] = dict(getattr(M, 'RACK_B', HID)); o['uarmR'] = dict(r=(-14, 0, -14)); o['farmR'] = dict(r=(-56, 0, 0))
    for k, s, t, sh, f in (('L', 1, -100, 146, 0), ('R', -1, -100, 146, 0)): o['thigh'+k] = dict(at=(1.7*s, 12.0, .6), r=(t+q, 0, 13*s)); o['shin'+k] = dict(r=(sh+18, 0, 0)); o['foot'+k] = dict(r=(f+44, 0, -6*s))
    return ground(o, 8, lift)
def ball(q=0, open_=0):      # 웅크려 어깨 껍질로 몸을 감싼 방어 자세
    return ground({'head': dict(at=(0, 18.2, -.2), r=(14, 0, 0)), **fun(16.5, -90), **pair(hood=dict(at=(2.2, 17.4, 1.2), r=(-24+q, -26, -34+open_)), uarm=dict(r=(-34, -34, 2)), farm=dict(r=(-52, 0, -18)), wing=dict(r=(0, 0, -6)), thigh=dict(r=(-108, 0, 16)), shin=dict(r=(140, 0, 0)), foot=dict(r=(-54, 0, -16))),
                   **guns(dict(getattr(M, 'RACK_R', HID)), dict(getattr(M, 'RACK_B', HID)), dict(r=(0, 0, 0)))}, 22)
# 분리 형태: 엎드린 몸통이 앞(+y), 나머지 부위는 떨어져 나란히 난다
def sp_x(k=0, dy=1.5):      # 머리, 팔, 손, 다리가 몸통 둘레에 흩어진다
    o = {'_body': (dy, 10), 'head': dict(at=(0, 23.6+k*.3, 1.5), r=(-10, 0, 0)), 'waist': dict(at=(0, 12.6-k*.3, -.6)), **{f'funnel{i}': dict(at=((1 if i < 3 else -1)*(3.4+2.2*(i % 3)), 20.4+1.6*(i % 3), -5.5), r=(-70, 0, (1 if i < 3 else -1)*-(10+12*(i % 3)))) for i in range(6)},
         **pair(hood=dict(at=(6.2, 20.0, .5), r=(0, 0, 8)), uarm=dict(at=(9.2+k*.4, 19.0, 2.6), r=(-60, 0, 10)), farm=dict(at=(6.6, 13.2, 1.2), r=(-26, 0, 0)), thigh=dict(at=(4.4+k*.3, 9.6, 1.0), r=(-20, 0, 16)), shin=dict(at=(3.6, 5.6, -.8), r=(26, 0, 0)), foot=dict(at=(2.2, .2, .6), r=(18, 0, -10)), wing=dict(r=(0, 0, -8))),
         **guns(dict(r=(62, 0, 0)), dict(p='torso', at=(2.6, 15.4, -4.2), r=(-20, 0, 0)), dict(r=(0, 0, 0)))}; return o
def split(gap=9.5, drop=2.6, dy=1.6, k=0, arms=None, wing=(-4, 0, -10), leg=(6, 8, 58), legx=1.5, at=None):      # 앞: 가슴과 머리, 뒤: 허리와 다리
    o = jet(dy=dy); o['head'] = dict(at=(0, 18.6, .2), r=(-62, 0, 0)); o['waist'] = dict(at=(0, 14.9-gap-k, drop)); a, b, c = leg; o.update(pair(thigh=dict(at=(legx, 12.2, 0), r=(a, 0, 4)), shin=dict(r=(b, 0, 0)), foot=dict(r=(c, 0, 0)), wing=dict(r=wing))); o.update(arms or {}); return o
SPA = pair(hood=dict(at=(3.6, 9.4, 3.0), r=(0, 0, 14)), uarm=dict(at=(3.9, 8.8, 3.2), r=(0, 0, 6)), farm=dict(r=(-8, 0, 0)))      # AGE-3: 팔은 뒤쪽 지원기에
SPF = pair(hood=dict(at=(4.0, 9.4, 1.6), r=(-88, 0, 0)), uarm=dict(at=(4.2, 8.6, 2.6), r=(-84, 0, 4)), farm=dict(r=(-6, 0, 0)))
SPL = {**pair(hood=dict(at=(7.6, 15.6, 2.8), r=(0, 0, 16)), uarm=dict(at=(8.4, 14.6, 3.0), r=(-172, 0, -4)), farm=dict(r=(-6, 0, 0)))}
def neobird(leg=0, dy=1.0): return wing_(jet(leg, dy=dy, hood=(0, 0, 24)), (6, 0, 34), (1.6, 17.4, -2.8))
# 형태별 자세: main 기본, alt 움직임 2번째 장면, left/right 선회 또는 걸음
def roll(p, a, y=0): q = dict(p); q['_roll'] = (a, y); return q
J_ = lambda **k: dict(main=jet(**k), alt=jet(5, dy=1.5, **k), left=roll(jet(**k), 26, 5), right=roll(jet(**k), -26, -5))
B_ = lambda low, **k: dict(main=beast(low=low, **k), alt=beast(hf=4, ff=3, low=low, **k), left=beast((-66, 34), 9, (-66, 6), 11, 79, .6, low, **k), right=beast((-20, 62), 9, (-124, 34), 11, 85, .3, low, **k))
POSES = dict(jet=J_(), pod=J_(hood=(-90, 0, 0)),
             sub=dict(main=sub(9), alt=sub(-9, 1.3), left=roll(sub(9), 20, 7), right=roll(sub(-9), -20, -7)),
             tank=dict(main=tank(), alt=tank(1.6), left=tank(.8), right=tank(1.2)),
             beast=B_(0), brute=B_(13), cannon=B_(13, hood=(-95, 0, 0)))      # cannon: 네 발로 버티고 어깨 포를 앞으로
V_ = lambda a, b, r=24, y=5: dict(main=a, alt=b, left=roll(a, r, y), right=roll(a, -r, -y))
POSES.update(neobird=V_(neobird(), neobird(5, 1.5)), ma=V_(ma(), ma(3, 1.6)), entry=V_(entry(), entry(1.6), 16), capsule=V_(capsule(7), capsule(-7, 1.3), 20, 7),
             raptor=dict(main=raptor(), alt=raptor(0, .3), left=raptor(26, .5), right=raptor(-26, .5)), trooper=dict(main=trooper(), alt=trooper(2, 2.), left=roll(trooper(4), 5, 4), right=roll(trooper(-2), -5, -4)),
             ball=dict(main=ball(), alt=ball(2, 3), left=roll(ball(), 4, 3), right=roll(ball(), -4, -3)), sp_x=V_(sp_x(), sp_x(2, 2.2), 14), sp_i=V_(split(), split(k=.8, dy=2.2), 20), sp_a=V_(split(10.5, 3.2, arms=SPA), split(10.5, 3.2, k=.8, dy=2.2, arms=SPA), 20),
             sp_f=V_(split(10.5, 3.2, arms=SPF), split(10.5, 3.2, k=.8, dy=2.2, arms=SPF), 16),
             sp_l=V_(split(12.5, 3.4, arms=SPL, legx=3.2), split(12.5, 3.4, k=1., dy=2.2, arms=SPL, legx=3.2), 20))
for _v in POSES.values():      # 변신 형태에서는 기수가 보인다
    for _q in _v.values(): _q.setdefault('nose', {})
# ---------- 자세 -> 파트별 세계 변환 ----------
def world(pose, fwd=0):
    W = M.world(pose); a, y = pose.get('_roll', (0, 0))
    if not (a or y or fwd): return W
    R = M.rotm(0, y, 0)@M.rotm(0, 0, a); c = np.array([0, 12.5+pose['_body'][0], 0]); return {p: (R@A, R@(t-c)+c+[0, 0, fwd], h) for p, (A, t, h) in W.items()}
# ---------- 변신 중간 장면: 부위마다 시작 시점을 달리한 관절 보간 ----------
WHEN = {'hood': (0, .5), 'wing': (0, .6), 'shield': (0, .5), 'rifle': (0, .5), 'bazooka': (0, .5), 'thigh': (.15, .8), 'shin': (.1, .75), 'foot': (.1, .7), 'uarm': (.3, .95), 'farm': (.3, .95), 'head': (.6, 1), '_body': (.2, 1), 'funnel': (.4, 1)}
def stage(stand, pose, t):
    ease = lambda n: (lambda q: q*q*(3-2*q))(min(1, max(0, (t-WHEN.get(n, (0, 1))[0])/(WHEN.get(n, (0, 1))[1]-WHEN.get(n, (0, 1))[0]))))
    o = {}; k = ease('_body'); a, b = stand['_body'], pose['_body']; o['_body'] = (a[0]+(b[0]-a[0])*k+(1.6*np.sin(np.pi*t) if t < 1 else 0), a[1]+(b[1]-a[1])*k)
    for p in M.ORDER:
        A, B = stand.get(p, HID if p == 'nose' else {}), pose.get(p, HID if p == 'nose' else {}); k = ease(p.rstrip('LR0123456789')); par = M.J[p][0]
        if A.get('p', par) != B.get('p', par) or A.get('hide') or B.get('hide'): o[p] = dict(B if k >= .5 else A); continue
        ra, rb = (np.array(q.get('r', (0, 0, 0)), float) for q in (A, B)); pa, pb = (np.array(q.get('at', M.J[p][1]), float) for q in (A, B)); o[p] = dict(r=tuple(ra+(rb-ra)*k), at=tuple(pa+(pb-pa)*k))
    return o
T = (.25, .5, .75, 1)
# ---------- 외부 기체 팩의 변신 (ms_import.py 가 메타에 넣은 tf) ----------
SWIM = {'sub', 'capsule'}; GAIT = dict(jet='bank', pod='bank', sub='bank', tank='roll', beast='gallop', brute='gallop', cannon='gallop', raptor='gallop', trooper='roll', ball='roll', **dict.fromkeys('neobird ma entry capsule sp_x sp_i sp_l sp_a sp_f'.split(), 'bank')); STAGES = {}
UNAME = dict(zeta='웨이브라이더', zz='G포트리스', wing_gundam='버드', wing_zero='네오 버드', epyon='와이번', airmaster='파이터', airmaster_burst='파이터', ashtaron='MA', ashtaron_hc='MA', heavens_sword='버드', aegis='MA', kyrios='비행', arios='비행',
             union_flag='크루즈', flag_custom2='크루즈', brave='크루즈', age2_normal='스트라이더', age2_double_bullet='스트라이더', age2_dark_hound='스트라이더', gafran='비행', baqto='비행', zedas='비행', zeydra='비행', mack_knife='비행', rising_freedom='MA',
             penelope='플라이트', xi_gundam='플라이트', mermaid_gundam='피시', flauros='포격', g_arcane='비행', elf_bullock='비행', aries='비행', muttowoooo='MA', flat='대기권 재돌입', kapool='수중', eagail='고속 보행', kimaris_trooper='트루퍼')      # 버튼에 보이는 형태 이름 (없으면 NAME)
def register(u):
    t = u.get('tf')
    if not t: return
    if t['kind'] != 'custom': TF[u['id']] = t['kind']; UNAME[u['id']] = t.get('name') or NAME[t['kind']]; return
    k = 'u_'+u['id']; TF[u['id']] = k; UNAME[u['id']] = NAME[k] = t.get('name') or '변신'
    def full(over, body=None):
        p = {n: dict(q) for n, q in {**M.LEGS['stand'], **M.RIGHT['mstand' if u.get('mel') else 'stand'], **M.LEFT['stand'], **M.HEAD['mid'], **M.FUN['stow'], **M.JET['off']}.items()}
        for n, q in (over or {}).items():
            e = dict(p.get(n, {}))
            if 'r' in q: e['r'] = tuple(q['r'])
            if 'd' in q: e['at'] = tuple(a+b for a, b in zip(M.J[n][1], q['d']))
            p[n] = e
        p['_body'] = tuple(body if body is not None else t.get('body') or (0, 0)); return p
    main = full(t.get('main')); mv = t.get('move', 'ground')
    if mv in ('fly', 'swim'):
        b = main['_body']; POSES[k] = dict(main=main, alt={**main, '_body': (b[0]+.6, b[1])}, left=roll(main, 20, 6), right=roll(main, -20, -6)); FLY_ = True
    else:
        wk = t.get('walk'); al = t.get('alt')
        POSES[k] = dict(main=main, alt=full(al[1]) if al else main, left=full(wk[0]) if wk else main, right=full(wk[1]) if wk else main)
    if t.get('stages'):
        b0 = t.get('body') or (0, 0); STAGES[k] = [full(q, (b0[0]*f, b0[1]*f)) for q, f in zip(t['stages'], (.25, .5, .75))]
    SPEED[k] = tuple(t.get('speed') or (1.4, .7)); GAIT[k] = 'bank' if mv in ('fly', 'swim') else t.get('gait', 'roll')
    if mv in ('fly', 'swim'): globals()['FLY'] = tuple(FLY)+(k,)
    if mv == 'swim': SWIM.add(k)
