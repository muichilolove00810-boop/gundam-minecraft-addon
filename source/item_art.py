# 재료 아이템 그림 다시 그리기 (바닐라 느낌 16x16 도트): 정련한 것은 주괴 모양, 원석은 울퉁불퉁한 덩어리
# create_addon.py 가 부른다: item_art.all() -> {경로: RGBA 배열}.  그림만 보기: python source/item_art.py <출력.png>
import numpy as np

def _ingot(face, top, side, edge, dark, mark=None):
    """비스듬한 주괴 (왼쪽 아래 -> 오른쪽 위). face = 앞면, top = 윗면, side = 끝면, edge = 반짝임, dark = 테두리"""
    im = np.zeros((16, 16, 4))
    yy, xx = np.mgrid[0:16, 0:16] + .5
    a = np.array([1, -1]) / np.sqrt(2); b = np.array([1, 1]) / np.sqrt(2)      # a = 긴 축, b = 두께 (아래쪽 +)
    c = np.array([8, 8.2]); u = (xx - c[0]) * a[0] + (yy - c[1]) * a[1]; v = (xx - c[0]) * b[0] + (yy - c[1]) * b[1]
    L, T0, T1 = 5.7, -3.3, 2.7      # 반 길이, 윗면 시작, 아랫면 끝
    body = (np.abs(u) <= L) & (v >= T0) & (v <= T1) & (np.abs(u) + np.maximum(T0 + 1.2 - v, 0) * 1.1 <= L + .2)
    topf = body & (v < -.9); endf = body & (u > L - 1.6) & ~topf
    im[body, :3] = face; im[topf, :3] = top; im[endf, :3] = side
    im[body, :3] = im[body, :3] * (1.04 - .05 * (u[body] + L) / (2 * L))[:, None]      # 왼쪽이 조금 밝게
    shine = topf & (np.abs(v + 2.3) < .55) & (u > -L + 1.5) & (u < L - 2.5); im[shine, :3] = edge
    im[body & (np.abs(v - 1.0) < .5) & (u > -L + 2) & (u < L - 3.2), :3] = np.asarray(face) * .86      # 앞면 아래쪽 그늘
    if mark is not None: im[body & (np.abs(v - .2) < .6) & (np.abs(u + .6) < 1.6), :3] = mark      # 합금 각인
    im[body, 3] = 255
    # 테두리: 몸 밖이면서 몸과 맞닿은 칸
    m = body; ring = np.zeros_like(m)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    ring &= ~m; im[ring, :3] = dark; im[ring, 3] = 255
    return im

def _raw(rock, rock_d, cry, cry_d, cry_h, dark, seed=5):
    """바닐라 원석처럼 뭉친 덩어리: 회색 돌 바탕에 파란 결정이 박힘"""
    im = np.zeros((16, 16, 4)); yy, xx = np.mgrid[0:16, 0:16] + .5
    lumps = [(6.0, 6.2, 2.9), (10.6, 5.4, 2.3), (10.2, 10.0, 2.8), (5.2, 10.6, 2.4), (8.2, 8.2, 2.9), (12.2, 8.2, 1.6), (7.6, 12.6, 1.8), (3.6, 8.2, 1.5)]
    m = np.zeros((16, 16), bool)
    for x, y, r in lumps: m |= np.hypot(xx - x, (yy - y) * 1.05) <= r
    m[0, :] = m[-1, :] = m[:, 0] = m[:, -1] = False
    rng = np.random.default_rng(seed); n = rng.random((16, 16))
    lt = 1.12 - .045 * ((xx - 8) + (yy - 8))      # 왼쪽 위에서 빛
    im[m, :3] = (np.asarray(rock, float)[None] * lt[m][:, None]); im[m & (n < .22), :3] = rock_d
    for x, y, r in ((6.6, 6.4, 2.0), (10.6, 6.6, 1.5), (9.2, 10.6, 2.1), (5.0, 11.2, 1.3)):      # 결정
        q = m & (np.hypot(xx - x, yy - y) <= r); im[q, :3] = cry
        im[q & ((xx - x) + (yy - y) > .6), :3] = cry_d; im[q & ((xx - x) + (yy - y) < -1.0), :3] = cry_h
    im[m, 3] = 255
    ring = np.zeros_like(m)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    ring &= ~m; im[ring, :3] = dark; im[ring, 3] = 255
    bot = m & ~np.roll(m, -1, 0); im[bot, :3] = np.asarray(rock_d) * .8      # 아래 가장자리 그늘
    return im

def all():
    return {
        'assets/nu_blocks/textures/item/ore/gundarium_ingot.png':      # 건다리움 주괴: 밝은 푸른 은색
            _ingot((150, 178, 214), (202, 222, 246), (112, 138, 178), (248, 252, 255), (44, 56, 84)),
        'assets/nu_blocks/textures/item/material/gundarium_alloy.png':      # 건다리움 합금: 어두운 강철 + 푸른 각인
            _ingot((116, 124, 140), (168, 178, 196), (84, 90, 104), (230, 236, 246), (30, 32, 40), mark=(96, 168, 240)),
        'assets/nu_blocks/textures/item/ore/raw_gundarium.png':      # 건다리움 원석: 돌 + 파란 결정
            _raw((132, 134, 140), (96, 98, 106), (110, 170, 240), (58, 98, 176), (214, 238, 255), (36, 38, 46)),
    }

def png_bytes(a):
    import zlib, struct
    a = np.clip(a, 0, 255).astype(np.uint8); h, w = a.shape[:2]
    raw = b''.join(b'\x00' + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b'')

if __name__ == '__main__':
    import sys
    from PIL import Image
    ims = [Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').resize((128, 128), Image.NEAREST) for a in all().values()]
    s = Image.new('RGBA', (len(ims) * 136, 136), (70, 70, 70, 255))
    for i, im in enumerate(ims): s.paste(im, (i * 136 + 4, 4), im)
    s.save(sys.argv[1])
