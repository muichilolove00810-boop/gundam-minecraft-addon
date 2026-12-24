# 무광 금속 텍스처 (128px, 이음매 없는 타일) - 전부 절차 생성
import numpy as np, zlib, struct
N=128
PAL={'white':'E2E3DE','navy':'191F31','yellow':'E5B32B','red':'B92A37','frame':'565B62','dark':'24272C','sensor':'35D07C','beam':'FF6FC4','flame':'5FB4FF','white_hot':'F2FBFF','fire':'FF8A2A',
     'crimson':'B51C26','darkred':'6B1420','black':'1C1D22','beam_y':'FFD65A','silver':'8B9199',
     'console':'7A7DBE','console2':'4A4B83','maroon':'7A1F38','hose':'7E8791','labels':'DDE3F2'}
EDGE_OFF=.6; EDGE_BAND=2.4      # 면 모양 가장자리 (shaders/item.fsh): 알파는 0/255 그대로 (게임이 불투명 물체로 그린다)
# 면 바로 바깥 띠(모서리에서 EDGE_BAND 픽셀까지)의 투명 칸에, 가장 가까운 모서리 선을 RGB 아래 5비트씩 15비트로 숨긴다:
#   비트 0~2 = 표식 101, 3~7 = 거리 (0~31 -> 0~EDGE_BAND), 8~14 = 안쪽 방향 각도 (128 단계). 셰이더가 이웃 9칸의 선으로 곧게 자른다
def edge_pack(rgb, d, nx, ny, off=EDGE_OFF):
    a=np.where(d>-off,255.,0.); band=(d<=-off)&(d>-off-EDGE_BAND)
    q=np.clip(np.round(-np.clip(d+off,-EDGE_BAND,0)/EDGE_BAND*31),0,31).astype(int); ai=np.round((np.arctan2(ny,nx)+np.pi)/(2*np.pi)*128).astype(int)%128
    v=5|(q<<3)|(ai<<8); o=np.clip(np.round(rgb),0,255).astype(int)
    o=np.where(band[...,None],(o&~31)|np.stack([v&31,(v>>5)&31,(v>>10)&31],-1),o)
    fake=(a==0)&~band&((o[...,0]&7)==5); o[...,0]=np.where(fake,o[...,0]^1,o[...,0])      # 띠 밖 투명 칸이 우연히 표식이 되지 않게
    return np.dstack([o.astype(float),a])
def edge_pad(img):      # 1칸 여백 (가장자리 칸 복사) - 여백 칸에서는 숨긴 선을 지운다 (자리가 1칸 어긋나므로)
    o=np.pad(img,((1,1),(1,1),(0,0)),'edge')
    if o.shape[2]==4:
        r=np.ones(o.shape[:2],bool); r[1:-1,1:-1]=False; z=r&(o[...,3]==0); o[...,0]=np.where(z,np.round(o[...,0])//8*8,o[...,0])
    return o
def edge_alpha(img):      # 미리보기·glTF 용: 숨긴 선으로 가장자리 거리 알파(0~255, 128 = 자르는 곳)를 되살린다. img: (h, w, 4) 0~255
    o=np.round(img).astype(int); H,W=o.shape[:2]; v=(o[...,0]&31)|((o[...,1]&31)<<5)|((o[...,2]&31)<<10); band=(o[...,3]==0)&((v&7)==5)
    if not band.any(): return img[...,3].astype(float)
    dT=-((v>>3)&31)/31*EDGE_BAND; th=((v>>8)&127)/128*2*np.pi-np.pi; nx,ny=np.cos(th),np.sin(th)
    d=np.where(o[...,3]>0,1e9,np.where(band,dT,-1e9)).astype(float)      # 자르는 곳 기준 거리 (안 +). 숨긴 거리는 이미 자르는 곳 기준
    sol=o[...,3]>0
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            if not(dx or dy): continue
            ys=slice(max(dy,0),H+min(dy,0)); xs=slice(max(dx,0),W+min(dx,0)); yt=slice(max(-dy,0),H+min(-dy,0)); xt=slice(max(-dx,0),W+min(-dx,0))
            b_=band[yt,xt]; c_=nx[yt,xt]*dx+ny[yt,xt]*dy+dT[yt,xt]; m_=sol[ys,xs]&b_
            d[ys,xs]=np.where(m_,np.minimum(d[ys,xs],c_),d[ys,xs])
    return np.clip(128+d*64,0,255)
def edge_clean(img):      # 미리보기·glTF 용 RGBA: 알파 = edge_alpha, 투명 칸의 색 = 이웃 불투명 칸 색 평균 (숨긴 선 비트가 가장자리에 얼룩으로 번지지 않게)
    o=np.array(img,float); al=edge_alpha(o); sol=(o[...,3]>0).astype(float); H,W=sol.shape; acc=np.zeros((H,W,3)); n=np.zeros((H,W))
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            ys=slice(max(dy,0),H+min(dy,0)); xs=slice(max(dx,0),W+min(dx,0)); yt=slice(max(-dy,0),H+min(-dy,0)); xt=slice(max(-dx,0),W+min(-dx,0))
            acc[ys,xs]+=o[yt,xt,:3]*sol[yt,xt,None]; n[ys,xs]+=sol[yt,xt]
    clr=(o[...,3]==0)&(n>0); o[...,:3]=np.where(clr[...,None],acc/np.maximum(n,1)[...,None],o[...,:3]); o[...,3]=al; return o
def edge_image(im, np_=np):      # 블렌더 그림(면 모양 페이지)의 알파를 edge_alpha 로 바꾼다 (한 번만)
    if im.get('nu_edge'): return
    w,h=im.size; a=np.empty(w*h*4,'f4'); im.pixels.foreach_get(a); a=np.round(a.reshape(h,w,4)[::-1]*255); a=edge_clean(a); im.pixels.foreach_set((a[::-1]/255).astype('f4').ravel()); im.update(); im.pack(); im['nu_edge']=1      # pack: 렌더가 원래 파일이 아니라 바꾼 픽셀을 쓰게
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
    v=1+amp*.010*smooth(rng,40,40); h=np.zeros((N,N)); chip=np.zeros((N,N))
    def line(x0,y0,x1,y1):
        ys=np.arange(min(y0,y1),max(y0,y1)+1)%N; xs=np.arange(min(x0,x1),max(x0,x1)+1)%N
        hor=y0==y1; v[np.ix_(ys,xs)]*=.74 if lum>.3 else .66; h[np.ix_(ys,xs)]=-1
        o=(ys+1)%N if hor else ys; p=xs if hor else (xs+1)%N
        v[np.ix_(o,p)]*=1.06 if lum>.3 else 1.22                     # 모서리 하이라이트
        sel=rng.random((len(o),len(p)))<.10; chip[np.ix_(o,p)]+=sel     # 모서리 마모
    if name in('white','navy','frame','silver','crimson','darkred','black'):
        # 불규칙 패널 분할
        line(0,0,127,0); line(0,64,127,64); line(0,0,0,63); line(72,0,72,64); line(40,64,40,127); line(100,64,100,127)
        line(72,36,127,36); line(0,96,40,96); line(22,20,50,20); line(22,20,22,40); line(60,84,60,104); line(60,104,84,104)
        for (x,y) in((5,5),(66,5),(5,58),(66,58),(78,6),(122,6),(78,42),(122,58),(6,70),(34,70),(6,121),(34,121),(46,70),(94,121),(106,70),(122,121)):
            v[y:y+2,x:x+2]*=.8; v[y+2,x:x+2]*=1.06; h[y:y+2,x:x+2]=-.6
        for k in range(4): v[46+4*k:48+4*k,84:104]*=.7; h[46+4*k:48+4*k,84:104]=-.7   # 방열 슬릿
    elif name in('yellow','red'):
        line(0,0,127,0); line(0,64,127,64); line(32,0,32,127); line(96,0,96,127)
    else: line(0,0,127,0); line(0,32,127,32); line(0,64,127,64); line(0,96,127,96)
    a=base*v[...,None]
    return a,h      # 매끈한 도장 (흠집·마모 없음)
def build(outdir):
    for i,n in enumerate(PAL):
        a,h=make(n,93+i); png(f'{outdir}/{n}.png',a); 
