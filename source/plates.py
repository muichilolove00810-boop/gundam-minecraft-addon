# 고급화: 장갑 덩어리의 넓은 면마다 테두리를 남기고 한 단 솟은 덧댄 판을 붙인다 (프라모델처럼 판이 겹친 느낌). 긴 면은 두 장으로 나눠 사이에 틈을 둔다
# ms_export.py 가 기체마다 부품 단위로 부른다. 기체마다 따로 만든 모양에도 똑같이 들어간다. 결과는 같은 입력이면 늘 같다
import numpy as np
from hull import hull

ARMOR = lambda c: isinstance(c, str) and len(c) == 1 and c.islower() and c not in 'dfs'
MIN_AREA, MIN_SIDE, EDGE, RISE, GAP = .45, .55, .11, .045, -.08      # GAP 음수: 자른 뒤 양쪽을 EDGE 만큼 들이므로 실제 틈은 GAP+2*EDGE
def frame_of(n, v):      # 면 안의 두 축: 가장 긴 변 방향과 그에 수직
    e = np.roll(v, -1, 0)-v; d = e[np.argmax(np.linalg.norm(e, axis=1))]; u = d/np.linalg.norm(d); return u, np.cross(n, u)
def clip(poly, a, k, keep):      # 볼록 다각형을 a·p 가 k 보다 keep(1: 크게, -1: 작게) 쪽으로 자른다
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i+1) % len(poly)]; sp, sq = keep*(p@a-k), keep*(q@a-k)
        if sp >= 0: out.append(p)
        if sp*sq < 0: out.append(p+(q-p)*(sp/(sp-sq)))
    return np.array(out) if len(out) >= 3 else None
def inset(poly, n, d):      # 각 변을 안쪽으로 d 만큼 옮긴 다각형 (볼록 다각형)
    c = poly.mean(0); out = poly
    for i in range(len(poly)):
        p, q = poly[i], poly[(i+1) % len(poly)]; t = q-p
        if np.linalg.norm(t) < 1e-6: continue
        m = np.cross(n, t/np.linalg.norm(t))
        if m@(c-p) < 0: m = -m
        out = clip(out, m, m@p+d, 1)
        if out is None: return None
    return out
def area(v): return np.linalg.norm(sum(np.cross(v[i], v[(i+1) % len(v)]) for i in range(len(v))))/2
def plates(prims, k=1.):
    """prims: [(색, 점들)] -> 덧댄 판이 더해진 목록. k: 기체 배율 (작은 기체도 같은 블록 두께로)"""
    out = list(prims); E, R_, G_ = EDGE/k, RISE/k, GAP/k; box = [(np.asarray(q, float).min(0), np.asarray(q, float).max(0)) for _, q in prims]
    def covered(i, q, n):      # 면 위에 다른 부품(통풍구, 홈, 표식...)이 올라앉아 있으면 판을 붙이지 않는다
        P_ = np.vstack([q-n*.05, q+n*(R_+.25)]); lo, hi = P_.min(0)-.02, P_.max(0)+.02
        for j, (a, b) in enumerate(box):
            if j == i or (a > hi).any() or (b < lo).any(): continue
            o = np.asarray(prims[j][1], float); d = (o-q.mean(0))@n
            if ((d > -.03) & (d < R_+.25)).any(): return True
        return False
    for i, (col, p) in enumerate(prims):
        if not ARMOR(col): continue
        p = np.asarray(p, float)
        if len(p) < 4 or np.ptp(p, 0).min() < .25: continue
        bm = hull(p); bm.normal_update(); fs = [(np.array(f.normal), np.array([x.co[:] for x in f.verts])) for f in bm.faces]; bm.free()
        for n, v in fs:
            if n[1] < -.6 or area(v) < MIN_AREA: continue      # 밑면과 좁은 면은 건너뛴다
            u, w = frame_of(n, v); a, b = np.ptp(v@u), np.ptp(v@w)
            if min(a, b) < MIN_SIDE: continue
            pieces = [v]
            if a > 1.9*b and a > 1.6:      # 긴 면: 가운데에 틈
                m = (v@u).min()+a/2; pieces = [x for x in (clip(v, u, m-G_/2, -1), clip(v, u, m+G_/2, 1)) if x is not None]
            for q in pieces:
                q = inset(q, n, E)
                if q is None or area(q) < .12 or covered(i, q, n): continue
                out.append((col, np.vstack([q-n*.01, q+n*R_])))
    return out
