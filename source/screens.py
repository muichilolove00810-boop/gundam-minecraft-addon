# 조종석 화면 텍스처 (움직이는 프레임) - 전부 절차 생성
import json, numpy as np
from textures import png
G = {'A':'0E11111F111111','B':'1E11111E11111E','C':'0F10101010100F','D':'1E11111111111E','E':'1F10101E10101F','F':'1F10101E101010','G':'0F10101711110F','H':'1111111F111111','I':'0E04040404040E','K':'11121418141211','L':'1010101010101F','M':'111B1515111111','N':'11191513111111','O':'0E11111111110E','P':'1E11111E101010','R':'1E11111E141211','S':'0F10100E01011E','T':'1F040404040404','U':'1111111111110E','V':'11111111110A04','W':'11111115151B11','X':'11110A040A1111','Y':'11110A04040404','Z':'1F01020408101F',
     '0':'0E11131519110E','1':'040C040404040E','2':'0E11010204081F','3':'1E01010E01011E','4':'02060A121F0202','5':'1F101E0101110E','7':'1F010204080808','6':'0E10101E11110E','8':'0E11110E11110E','9':'0E11110F01010E','-':'0000001F000000','/':'01010204081010','.':'00000000000C0C',' ':'00000000000000'}
class Cv:
    def __init__(s, w, h, bg, a=255): s.a = np.zeros((h, w, 4)); s.a[...] = (*bg, a); s.w, s.h = w, h
    def box(s, x, y, w, h, c, a=255): s.a[max(0, int(y)):int(y+h), max(0, int(x)):int(x+w)] = (*c, a)
    def frame(s, x, y, w, h, c): s.box(x, y, w, 1, c); s.box(x, y+h-1, w, 1, c); s.box(x, y, 1, h, c); s.box(x+w-1, y, 1, h, c)
    def line(s, x0, y0, x1, y1, c):
        n = int(max(abs(x1-x0), abs(y1-y0)))+1
        for t in np.linspace(0, 1, n):
            x, y = int(x0+(x1-x0)*t), int(y0+(y1-y0)*t)
            if 0 <= x < s.w and 0 <= y < s.h: s.a[y, x] = (*c, 255)
    def ring(s, x, y, r, c, t=1.0):
        yy, xx = np.mgrid[0:s.h, 0:s.w]; s.a[np.abs(np.hypot(xx-x, yy-y)-r) < t] = (*c, 255)
    def text(s, x, y, t, c, k=1):
        for ch in t:
            b = bytes.fromhex(G.get(ch, G[' ']))
            for j, r in enumerate(b):
                for i in range(5):
                    if r >> (4-i) & 1: s.box(x+i*k, y+j*k, k, k, c)
            x += 6*k
BL, CY, WH, RD, LB = (24, 66, 150), (112, 205, 238), (235, 245, 255), (226, 58, 104), (74, 138, 214)
def icon(cv, n, x, y, c):      # 무기 옆모습
    if n == 'rifle': [cv.box(x+a, y+b, w, h, c) for a, b, w, h in ((0, 8, 22, 12), (20, 4, 46, 12), (64, 7, 34, 7), (98, 9, 14, 3), (30, 16, 7, 13), (54, 15, 8, 11), (30, 0, 16, 4))]
    if n == 'bazooka': [cv.box(x+a, y+b, w, h, c) for a, b, w, h in ((0, 3, 18, 18), (18, 5, 76, 14), (94, 2, 18, 20), (54, 19, 6, 11), (24, 19, 16, 8), (60, 0, 14, 5))]
    if n == 'saber': cv.box(x, y+8, 24, 8, c); cv.box(x+24, y+6, 4, 12, WH); cv.box(x+30, y+9, 82, 6, (255, 130, 205))
    if n == 'funnel':
        for k in range(6): [cv.line(x+6+k*14+i, y+28, x+18+k*18+i, y, c) for i in range(5)]
    if n == 'vulcan': [cv.box(x+4, y+2+k*9, 46, 5, c) for k in range(3)]; [cv.box(x+60+k*14, y+3+(k % 3)*9, 8, 3, (255, 214, 90)) for k in range(4)]
    if n == 'none': cv.ring(x+56, y+14, 13, c); cv.ring(x+56, y+14, 6, c)
def main(n, f, F):
    c = Cv(256, 176, BL); rng = np.random.default_rng(7)
    c.a[::4, :, :3] *= .94; c.frame(2, 2, 252, 172, LB)
    c.box(8, 8, 84, 9, WH); c.text(98, 9, TX['code'], CY); c.text(8, 22, TX['name'], WH, 2)
    for i, w in enumerate((96, 70, 88, 52)): c.box(8, 42+i*6, w if (f+i) % 5 else w*.6, 2, CY)
    c.box(8, 68, 18, 2, RD); c.box(30, 68, 10, 2, RD)
    c.box(8, 78, 124, 62, LB); c.box(9, 79, 122, 60, (150, 214, 240)); c.box(9, 79, 122, 11, (40, 92, 178)); c.text(13, 81, TX['weapons'][n], WH); icon(c, n, 14, 98, (20, 44, 96))
    for i in range(12):
        w = 6+int(16*abs(np.sin(i*1.7+f*2*np.pi/F))); c.box(138, 80+i*5, w, 3, (RD, CY, LB)[i % 3])
    x, y, r = 206, 62, 34; c.ring(x, y, r, CY, 1.3); c.ring(x, y, r*.55, LB, .8); c.line(x-44, y, x+44, y, LB); c.line(x, y-42, x, y+42, LB)
    a = 2*np.pi*f/F; c.line(x, y, x+r*np.cos(a), y+r*np.sin(a), WH)
    for k in range(5):
        q, d = rng.uniform(0, 6.28), rng.uniform(8, 30); c.box(x+d*np.cos(q)-1, y+d*np.sin(q)-1, 3, 3, RD if (f+k) % F < F*.7 else BL)
    c.frame(178, 108, 64, 30, CY)
    for i in range(6): c.box(182, 112+i*4, 10+rng.integers(0, 44), 1, WH)
    for i in range(30): h = 3+int(9*abs(np.sin(i*.6+2*np.pi*f/F))); c.box(10+i*5, 168-h, 3, h, CY if i % 7 else RD)
    c.text(172, 148, 'FUSION OK', CY); c.text(172, 159, 'PSYCO-FRAME', RD if f % F < F/2 else WH)
    return c.a
def hud(f, F):      # 왼쪽 위에 떠 있는 반투명 창
    c = Cv(256, 144, (8, 18, 52), 96); c.frame(0, 0, 256, 144, LB); c.frame(1, 1, 254, 142, LB)
    c.box(10, 100, 60, 7, CY); c.text(10, 112, 'TARGET SCAN', WH)
    for i, w in enumerate((74, 52, 66)): c.box(10, 124+i*5, w, 2, LB)
    for i in range(13): c.box(206, 10+i*7, 8+int(26*abs(np.sin(i*1.3+2*np.pi*f/F))), 4, (RD, CY)[i % 2])
    a = 2*np.pi*f/F; r = 26+3*np.sin(a); c.ring(120, 58, r, CY, 1); [c.line(120+dx*(r-6), 58+dy*(r-6), 120+dx*(r+8), 58+dy*(r+8), WH) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    c.text(150, 124, TX['org'], RD); return c.a
def side(f, F):
    c = Cv(128, 192, (8, 18, 52), 96); c.frame(0, 0, 128, 192, LB); c.text(8, 8, 'THRUSTER', WH); c.text(8, 100, 'FUNNEL', WH)
    for i in range(8): c.box(10+i*14, 88-int(20+40*abs(np.sin(i*.9+2*np.pi*f/F))), 8, 62, CY if i % 3 else RD, 220); c.box(10+i*14, 90, 8, 60, (8, 18, 52), 96)
    c.text(8, 100, 'FUNNEL', WH)
    for i in range(6): c.box(10+i*18, 116, 10, 40, LB); c.box(10+i*18, 116+(f*5+i*7) % 34, 10, 5, WH)
    c.frame(0, 0, 128, 192, LB); c.text(8, 168, TX['mark'], RD, 2); return c.a
def low(f, F):
    c = Cv(128, 128, BL); c.frame(1, 1, 126, 126, CY)
    for i in range(7): c.box(8, 12+i*12, 30, 8, LB); c.box(8, 12+i*12, 4+(f*3+i*9) % 26, 8, CY)
    for i in range(16): c.box(48, 12+i*6, 14+int(50*abs(np.sin(i*2.1))), 2, CY if (i+f) % 6 else WH)
    c.text(8, 110, 'SYSTEM 93', WH); return c.a
def build(out, cfg):
    global TX, BL, CY, LB
    TX = cfg['screen']; BL, CY, LB = TX.get('colors', (BL, CY, LB))
    F = 12
    def save(n, fs, t=3):
        h, w = fs[0].shape[:2]; png(f'{out}/{n}.png', np.concatenate(fs)); json.dump({'animation': {'frametime': t, 'width': w, 'height': h}}, open(f'{out}/{n}.png.mcmeta', 'w'))
    if cfg.get('ntd'): import ntd; q = [np.dstack([ntd.draw(384, 264, f/6, f), np.full((264, 384), 255.)]) for f in range(6)]; save('scr_ntd', q)
    for n in TX['weapons']: save('scr_'+n, [main(n, f, F) for f in range(F)])
    save('scr_hud', [hud(f, F) for f in range(F)]); save('scr_side', [side(f, F) for f in range(F)]); save('scr_low', [low(f, F) for f in range(F)], 4)
