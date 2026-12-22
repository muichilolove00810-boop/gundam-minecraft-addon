# 효과음 : blender -b --python sounds.py -- <리소스팩 폴더>     ffmpeg 필요
# 공개 음원(snd_src, 전부 CC0)을 자르고 겹쳐서 만든다. 기계음(모터, 유압, 금속 울림, 비프)은 쓰지 않는다. 크기는 LV 표(가장 큰 0.1초의 평균 크기, dB)로 맞춘다
import numpy as np, sys, os, json, subprocess
SR = 44100; rng = np.random.default_rng(93); pi = np.pi; SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snd_src')
T = lambda d: np.arange(int(SR*d))/SR
def filt(x, lo=None, hi=None, o=2):      # 부드러운 주파수 대역 통과
    n = len(x); F = np.fft.rfft(x, 2*n); f = np.fft.rfftfreq(2*n, 1/SR)+1e-6; g = np.ones_like(f)
    if lo: g /= np.sqrt(1+(lo/f)**(2*o))
    if hi: g /= np.sqrt(1+(f/hi)**(2*o))
    return np.fft.irfft(F*g)[:n]
def src(n, k=1., d=None, lo=None, hi=None, a=.002, r=.08):      # 음원 읽기: k 재생 속도(음높이), d 길이, a/r 앞뒤 부드럽게
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SRC}/{n}.ogg', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').astype(float)
    x = np.interp(np.arange(0, len(x)-1, k), np.arange(len(x)), x); x = x[:int(SR*d)] if d else x; x = filt(x, lo, hi) if lo or hi else x.copy(); t = np.arange(len(x))/SR
    return x/np.abs(x).max()*np.minimum(1, np.minimum(t/a, (t[-1]-t)/r))
def mix(*xs):      # (시작 초, 크기, 소리)
    o = np.zeros(max(int(SR*s)+len(x) for s, _, x in xs))
    for s, g, x in xs: i = int(SR*s); o[i:i+len(x)] += x*g
    return o
def rev(x, d=1., m=.2, hi=2200):      # 야외 잔향
    t = T(d*1.4); ir = filt(rng.standard_normal(len(t)), 100, hi, 1)*np.exp(-t/(d/3.5)); ir /= np.sqrt((ir**2).sum()); n = len(x)+len(ir); w = np.fft.irfft(np.fft.rfft(x, n)*np.fft.rfft(ir, n), n)[:n]; w[:len(x)] += x/m; return w
def swell(x, d, a, r): x = x[:int(SR*d)]; t = np.arange(len(x))/SR; return x*np.sin(np.clip(np.minimum(t/a, (t[-1]-t)/r), 0, 1)*pi/2)      # 게임이 겹쳐 가며 되풀이하는 소리: 앞뒤를 천천히
def whoosh(d, c, w, hi): t = T(d); return filt(rng.standard_normal(len(t)), 250, hi)*np.exp(-((t-c)/w)**2)
S = {}
for i, (n, k) in enumerate((('laserLarge_000', .95), ('laserLarge_001', .92), ('laserLarge_003', .95))): S[f'beam_rifle{i+1}'] = rev(mix((0, 1, src(n, k, hi=5200)), (0, .5, src('explosionCrunch_004', 1.3, .5, hi=900))), .9)
for i, (n, k) in enumerate((('laserSmall_000', .9), ('laserSmall_003', .95), ('laserSmall_002', .85))): S[f'funnel_fire{i+1}'] = rev(src(n, k, hi=4200), .5, .15)
S['beam_hit'] = rev(mix((0, 1, src('explosionCrunch_000', .95, hi=2600)), (0, .25, src('laserSmall_003', .6, hi=3000))), .7)
S['bazooka'] = rev(mix((0, 1, src('explosionCrunch_004', 1.1, 1., hi=1500)), (.02, .55, src('k3_rocket_01', 1., 1.7, hi=2400, r=.8))), 1.1)
for i, (n, k) in enumerate((('explosionCrunch_001', .72), ('explosionCrunch_003', .78), ('k3_explosion_01', .9))): S[f'explosion{i+1}'] = rev(mix((0, .8, src(n, k, hi=2200, r=.5)), (0, .8, src('lowFrequency_explosion_000', .8, r=.8))), 2., .3, 1500)
for i, k in enumerate((1.5, 1.65, 1.8)): S[f'vulcan{i+1}'] = rev(src('explosionCrunch_000', k, .16, lo=90, hi=2800, r=.1), .3, .12)
# 빔 사벨: 웅웅거리는 배음을 빼고 바람 소리 위주로
S['saber_on'] = rev(mix((0, .7, src('forceField_001', 1., .6, hi=900, a=.03, r=.4)), (0, .5, whoosh(.5, .14, .09, 2600))), .5, .15)
S['saber_hum'] = swell(src('k3_loop_ambient_01', .8, 2.4, lo=60, hi=420), 2.4, .35, .35)
for i in range(2): x = whoosh(.6, .2, .1, 1700+500*i); S[f'saber_swing{i+1}'] = rev(x/np.abs(x).max(), .4, .12)
S['saber_hit'] = rev(mix((0, 1, src('explosionCrunch_002', 1., .7, hi=2600, r=.4)), (0, .5, src('explosionCrunch_004', 1.2, .6))), .6)
# 발소리, 착지: 흙과 바닥이 울리는 낮은 소리만
for i, (n, k) in enumerate((('explosionCrunch_004', .95), ('explosionCrunch_004', .85), ('lowFrequency_explosion_001', 1.05), ('lowFrequency_explosion_001', .95))): S[f'step{i+1}'] = rev(src(n, k, .8, hi=650, a=.004, r=.45), .7, .2, 900)
S['land'] = rev(mix((0, 1, src('lowFrequency_explosion_000', .9, 1.6, hi=900, r=.8)), (0, .3, src('explosionCrunch_001', .7, hi=1200, r=.5))), 1.3, .25, 1200)
S['dock'] = rev(src('impactMetal_001', .9, hi=700), .4, .12, 900); S['undock'] = rev(src('impactMetal_002', .85, hi=700), .4, .12, 900)
S['jet_loop'] = swell(src('thrusterFire_000', .9, 1.6, lo=50, hi=1500), 1.6, .3, .6); S['jet_start'] = rev(src('k3_rocket_01', 1.05, 1.6, hi=1900, a=.02, r=.9), .8, .15)
S['funnel_launch'] = rev(mix(*[(.09*i, .6, src('k3_teleport_01', 1.+.06*i, .3, hi=2200, a=.02, r=.2)) for i in range(4)]), .7)
S['shield_block'] = rev(mix((0, 1, src('impactMetal_000', .8, hi=1500)), (0, .7, src('explosionCrunch_000', 1.1, .4, hi=1500, r=.3))), .7); S['barrier'] = rev(src('forceField_000', .9, hi=1600, a=.02, r=.5), .7)
S['boot'] = rev(src('k3_teleport_02', .8, 2., hi=900, a=.3, r=1.2), .8, .15); S['ui'] = src('impactMetal_000', 1.7, .2, hi=1400, r=.12)
S['cockpit'] = swell(src('k3_loop_ambient_01', .65, 4., hi=260), 4., .7, .7)
#   크기(dB)와 들리는 거리(블록)
LV = dict(explosion=(-15, 160), bazooka=(-18, 128), beam_rifle=(-20, 112), beam_hit=(-21, 64), land=(-20, 96), step=(-21, 48), saber_hit=(-20, 48), saber_swing=(-26, 32), saber_on=(-26, 32), saber_hum=(-42, 16), vulcan=(-24, 64), funnel_fire=(-25, 48), funnel_launch=(-27, 48),
          jet_start=(-25, 64), jet_loop=(-30, 40), shield_block=(-22, 48), barrier=(-27, 32), dock=(-28, 32), undock=(-29, 32), boot=(-31, 24), ui=(-32, 16), cockpit=(-44, 16))
def level(x): k = int(.1*SR); c = np.cumsum(np.r_[0., x**2]); return 10*np.log10(max(1e-12, (c[k:]-c[:-k]).max()/k if len(x) > k else (x**2).mean()))
def build(rp):
    d = f'{rp}/assets/nu/sounds'; os.makedirs(d, exist_ok=True); js = {}; keep = {n+'.ogg' for n in S}
    for f in os.listdir(d):
        if f.endswith('.ogg') and f not in keep: os.remove(f'{d}/{f}')      # 이제 안 쓰는 소리 (이 스크립트가 만들던 것)
    for n, x in S.items():
        g = n.rstrip('0123456789'); lv, far = LV[g]; x = filt(x-x.mean(), 25); x = x*10**((lv-level(x))/20); pk = np.abs(x).max(); x = x if pk < .8 else np.tanh(x/pk*1.2)/np.tanh(1.2)*.8
        if g not in ('jet_loop', 'saber_hum', 'cockpit'): k = int(.03*SR); x[-k:] *= np.linspace(1, 0, k)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', '5', f'{d}/{n}.ogg'], input=x.astype('<f4').tobytes(), check=True)
        js.setdefault(g, {'sounds': []})['sounds'].append({'name': 'nu:'+n, 'attenuation_distance': far}); print('SN %-15s %.2fs %6.1f dB 최대 %.2f' % (n, len(x)/SR, level(x), np.abs(x).max()))
    json.dump(js, open(f'{rp}/assets/nu/sounds.json', 'w'), indent=1); print('SND', len(S), 'files', len(js), 'events')
if __name__ == '__main__': build(os.path.abspath(sys.argv[sys.argv.index('--')+1]))
