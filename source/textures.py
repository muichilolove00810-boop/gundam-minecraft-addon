# 무광 금속 텍스처 (128px, 이음매 없는 타일) - 전부 절차 생성
import numpy as np, zlib, struct
N=128
PAL={'white':'E2E3DE','navy':'191F31','yellow':'E5B32B','red':'B92A37','frame':'565B62','dark':'24272C','sensor':'35D07C','beam':'FF6FC4','flame':'5FB4FF','white_hot':'F2FBFF','fire':'FF8A2A',
     'crimson':'B51C26','darkred':'6B1420','black':'1C1D22','beam_y':'FFD65A','silver':'8B9199',
     'console':'7A7DBE','console2':'4A4B83','maroon':'7A1F38','hose':'7E8791','labels':'DDE3F2'}
def png(path,a):
    a=np.clip(a,0,255).astype(np.uint8); h,w,c=a.shape
    raw=b''.join(b'\0'+a[i].tobytes() for i in range(h))
    ck=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR',struct.pack('>IIBBBBB',w,h,8,{3:2,4:6,1:0}[c],0,0,0))+ck(b'IDAT',zlib.compress(raw,9))+ck(b'IEND',b''))
def smooth(rng,sx,sy):
    f=np.fft.fft2(rng.standard_normal((N,N))); fx=np.fft.fftfreq(N)[None]; fy=np.fft.fftfreq(N)[:,None]
    g=np.real(np.fft.ifft2(f*np.exp(-2*(np.pi**2)*((fx*sx)**2+(fy*sy)**2)))); return g/g.std()
def make(name,seed):
    rng=np.random.default_rng(seed); base=np.array([int(PAL[name][i:i+2],16) for i in(0,2,4)],float)
    if name in('beam','beam_y','sensor','flame','white_hot','fire'):
        v=smooth(rng,5,5)*.06+1; a=base*v[...,None]; a+=np.clip(v-1.02,0,1)[...,None]*700; return a,np.zeros((N,N))
    lum=base.mean()/255; amp={'dark':.7}.get(name,1.0)
    # 헤어라인 + 미세 입자 + 얼룩
    v=1+amp*(.020*smooth(rng,9,.35)+.016*rng.standard_normal((N,N))+.028*smooth(rng,14,14)); h=np.zeros((N,N)); chip=np.zeros((N,N))
    def line(x0,y0,x1,y1):
        ys=np.arange(min(y0,y1),max(y0,y1)+1)%N; xs=np.arange(min(x0,x1),max(x0,x1)+1)%N
        hor=y0==y1; v[np.ix_(ys,xs)]*=.66 if lum>.3 else .58; h[np.ix_(ys,xs)]=-1
        o=(ys+1)%N if hor else ys; p=xs if hor else (xs+1)%N
        v[np.ix_(o,p)]*=1.09 if lum>.3 else 1.35                     # 모서리 하이라이트
        sel=rng.random((len(o),len(p)))<.10; chip[np.ix_(o,p)]+=sel     # 모서리 마모
    if name in('white','navy','frame','silver','crimson','darkred','black'):
        # 불규칙 패널 분할
        line(0,0,127,0); line(0,64,127,64); line(0,0,0,63); line(72,0,72,64); line(40,64,40,127); line(100,64,100,127)
        line(72,36,127,36); line(0,96,40,96); line(22,20,50,20); line(22,20,22,40); line(60,84,60,104); line(60,104,84,104)
        for (x,y) in((5,5),(66,5),(5,58),(66,58),(78,6),(122,6),(78,42),(122,58),(6,70),(34,70),(6,121),(34,121),(46,70),(94,121),(106,70),(122,121)):
            v[y:y+2,x:x+2]*=.72; v[y+2,x:x+2]*=1.1; h[y:y+2,x:x+2]=-.6
        for k in range(4): v[46+4*k:48+4*k,84:104]*=.7; h[46+4*k:48+4*k,84:104]=-.7   # 방열 슬릿
    elif name in('yellow','red'):
        line(0,0,127,0); line(0,64,127,64); line(32,0,32,127); line(96,0,96,127)
    else: line(0,0,127,0); line(0,32,127,32); line(0,64,127,64); line(0,96,127,96)
    a=base*v[...,None]
    scr=(smooth(rng,7,.3)>3.0)                                       # 잔흠집
    metal=np.array([150,154,160.]); k=np.clip(chip+scr*.5,0,1)[...,None]*(.45 if lum<.6 else .30)
    return a*(1-k)+metal*k,h
def build(outdir):
    for i,n in enumerate(PAL):
        a,h=make(n,93+i); png(f'{outdir}/{n}.png',a); 
