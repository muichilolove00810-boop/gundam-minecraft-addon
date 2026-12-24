# 베드락 소형 무장 아이콘: 자바와 같은 기체 무기 모델(JSON)을 직접 그려(평면 음영) 64px 아이콘으로
# blender -b --factory-startup --python bedrock_gear.py -- <출력 폴더>      -> <출력>/<id>.png  (bedrock_pack.py 가 가져간다)
import sys, os, json, struct, zlib, bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gear as G
out = os.path.abspath(sys.argv[sys.argv.index('--')+1]); A = os.path.abspath(HERE+'/../nu_gundam_resourcepack/assets'); os.makedirs(out, exist_ok=True)
IMG = {}
def image(ns, n):
    if (ns, n) not in IMG:
        i = bpy.data.images.load(f'{A}/{ns}/textures/item/{n}.png'); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w*h*4, 'f4'); i.pixels.foreach_get(a); IMG[ns, n] = a.reshape(h, w, 4)[::-1].copy(); bpy.data.images.remove(i)
    return IMG[ns, n]
def png(path, a):
    h, w, _ = a.shape; raw = b''.join(b'\0'+a[i].tobytes() for i in range(h)); ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b''))
def R3(x, y, z):      # 자바 요소 회전 (Z*Y*X)
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])@np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
# 면: 이름 -> (법선 축, 부호, 네 꼭짓점의 부호)
FACE = {'east': (0, 1), 'west': (0, -1), 'up': (1, 1), 'down': (1, -1), 'south': (2, 1), 'north': (2, -1)}
def quads(src):
    m = json.load(open(f'{A}/ms/models/item/{src}.json', encoding='utf8')); tx = m['textures']
    tn = [t['default'] for t in json.load(open(f'{A}/ms/items/{src}.json', encoding='utf8'))['model'].get('tints', [])]; Q = []
    for e in m['elements']:
        fr, to = np.array(e['from'], float), np.array(e['to'], float); c = (fr+to)/2; h = (to-fr)/2; r = e.get('rotation', {}); R = R3(r.get('x', 0), r.get('y', 0), r.get('z', 0))
        o = np.array(r.get('origin', c), float)
        for s, f in e['faces'].items():
            t = tx[f['texture'][1:]]
            if t.endswith('glow'): continue
            ns, p = t.split(':item/'); im = image(ns, p); H, W = im.shape[:2]; u0, v0, u1, v1 = f['uv']; u0, u1 = sorted((u0, u1)); v0, v1 = sorted((v0, v1))
            reg = im[int(v0*H/16):max(int(v0*H/16)+1, int(np.ceil(v1*H/16))), int(u0*W/16):max(int(u0*W/16)+1, int(np.ceil(u1*W/16)))].reshape(-1, 4)
            if reg[:, 3].mean() < .3: continue
            col = (reg[:, :3]*reg[:, 3:]).sum(0)/max(reg[:, 3].sum(), 1e-6); ti = f.get('tintindex')
            if ti is not None and ti < len(tn): col = col*np.array([tn[ti] >> 16 & 255, tn[ti] >> 8 & 255, tn[ti] & 255])/255
            ax, sg = FACE[s]; a1, a2 = [k for k in range(3) if k != ax]; P = []
            for d1, d2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = np.zeros(3); v[ax] = sg*h[ax]; v[a1] = d1*h[a1]; v[a2] = d2*h[a2]; P.append(R@(c+v-o)+o)
            n = np.zeros(3); n[ax] = sg; Q.append((np.array(P), R@n, col))
    return Q
VIEW = dict(gun=(0, 90, -40), blade=(0, 90, -45), shield=(0, 90, 0), pack=(25, 135, 0))      # 아이콘 보는 방향 (화면 = x 오른쪽, y 위, 보는 쪽 +z)
L = np.array([.4, .7, .6]); L /= np.linalg.norm(L)
def icon(g, N=64, SS=4):
    Q = sum((quads(s) for s in g['parts']), []); x, y, z = np.radians(VIEW[g['kind']])
    V = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])@np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])@np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    F = np.diag([-1., 1, 1]) if g['kind'] == 'gun' else np.eye(3)      # 총은 좌우를 뒤집어 총구가 오른쪽 위로
    Q = [(P@V.T@F, F@V@n, c) for P, n, c in Q]; Q = [q for q in Q if q[1][2] > 1e-4]      # 앞을 보는 면만
    allp = np.concatenate([P for P, _, _ in Q]); lo, hi = allp[:, :2].min(0), allp[:, :2].max(0); M = N*SS; sc = (M-2*SS*2)/max(hi-lo); off = (M-(hi-lo)*sc)/2
    img = np.zeros((M, M, 4)); dep = np.full((M, M), -1e9); yy, xx = np.mgrid[0:M, 0:M]+.5
    for P, n, c in Q:
        p = (P[:, :2]-lo)*sc+off; p[:, 1] = M-p[:, 1]; zc = P[:, 2].mean()
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, M), min(y1, M)
        if x1 <= x0 or y1 <= y0: continue
        X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]; ins = np.ones(X.shape, bool); area = 0
        for k in range(4): a, b = p[k], p[(k+1) % 4]; area += a[0]*b[1]-b[0]*a[1]
        for k in range(4):
            a, b = p[k], p[(k+1) % 4]; cr = (b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]); ins &= (cr*np.sign(area) >= -1e-6) if area else False
        sh = .55+.45*max(0., float(n@L)); m = ins & (zc > dep[y0:y1, x0:x1]); dep[y0:y1, x0:x1][m] = zc; img[y0:y1, x0:x1][m] = [*(np.clip(c*sh, 0, 1)), 1]
    a = img.reshape(N, SS, N, SS, 4); al = a[..., 3].mean((1, 3)); rgb = (a[..., :3]*a[..., 3:]).sum((1, 3))/np.maximum(a[..., 3].sum((1, 3))[..., None], 1e-6)
    edge = (al > 0)&(al < 1); al = np.where(al > .02, np.maximum(al, .0), 0)
    png(f'{out}/{g["id"]}.png', np.round(np.concatenate([rgb, al[..., None]], 2)*255).clip(0, 255).astype('u1')); print('GEARICON', g['id'], len(Q))
for g in G.GEAR: icon(g)
json.dump({'GEAR': G.GEAR, 'RECIPE': G.RECIPE}, open(f'{out}/gear.json', 'w', encoding='utf8'), ensure_ascii=False)
