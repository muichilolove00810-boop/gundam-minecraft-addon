# 작은 NBT 읽기·쓰기 (구조물 .nbt, gzip). 값은 (태그 번호, 값) 짝: 쓰기 때 원래 형식을 그대로 지킨다
import gzip, struct, io
def _r(f, t):
    if t == 1: return struct.unpack('>b', f.read(1))[0]
    if t == 2: return struct.unpack('>h', f.read(2))[0]
    if t == 3: return struct.unpack('>i', f.read(4))[0]
    if t == 4: return struct.unpack('>q', f.read(8))[0]
    if t == 5: return struct.unpack('>f', f.read(4))[0]
    if t == 6: return struct.unpack('>d', f.read(8))[0]
    if t == 7: n = struct.unpack('>i', f.read(4))[0]; return f.read(n)
    if t == 8: n = struct.unpack('>H', f.read(2))[0]; return f.read(n).decode('utf-8', 'surrogatepass')
    if t == 9:
        et = f.read(1)[0]; n = struct.unpack('>i', f.read(4))[0]; return (et, [_r(f, et) for _ in range(n)])
    if t == 10:
        d = {}
        while True:
            tt = f.read(1)[0]
            if tt == 0: return d
            k = f.read(struct.unpack('>H', f.read(2))[0]).decode('utf-8'); d[k] = (tt, _r(f, tt))
    if t == 11: n = struct.unpack('>i', f.read(4))[0]; return list(struct.unpack(f'>{n}i', f.read(4*n)))
    if t == 12: n = struct.unpack('>i', f.read(4))[0]; return list(struct.unpack(f'>{n}q', f.read(8*n)))
    raise ValueError(t)
def _w(f, t, v):
    if t == 1: f.write(struct.pack('>b', v))
    elif t == 2: f.write(struct.pack('>h', v))
    elif t == 3: f.write(struct.pack('>i', v))
    elif t == 4: f.write(struct.pack('>q', v))
    elif t == 5: f.write(struct.pack('>f', v))
    elif t == 6: f.write(struct.pack('>d', v))
    elif t == 7: f.write(struct.pack('>i', len(v))); f.write(v)
    elif t == 8: b = v.encode('utf-8'); f.write(struct.pack('>H', len(b))); f.write(b)
    elif t == 9:
        et, xs = v; f.write(bytes([et if xs else (et or 0)])); f.write(struct.pack('>i', len(xs)))
        for x in xs: _w(f, et, x)
    elif t == 10:
        for k, (tt, x) in v.items(): f.write(bytes([tt])); b = k.encode('utf-8'); f.write(struct.pack('>H', len(b))); f.write(b); _w(f, tt, x)
        f.write(b'\0')
    elif t == 11: f.write(struct.pack('>i', len(v))); f.write(struct.pack(f'>{len(v)}i', *v))
    elif t == 12: f.write(struct.pack('>i', len(v))); f.write(struct.pack(f'>{len(v)}q', *v))
def load(p):
    f = io.BytesIO(gzip.open(p).read()); t = f.read(1)[0]; f.read(struct.unpack('>H', f.read(2))[0]); return _r(f, t)
def save(p, root):
    f = io.BytesIO(); f.write(b'\x0a\0\0'); _w(f, 10, root); open(p, 'wb').write(gzip.compress(f.getvalue(), mtime=0))
