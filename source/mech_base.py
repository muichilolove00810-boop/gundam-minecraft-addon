# 218기 공용 골격 (model.py 의 자세 계산에 쓴다)
from kit import *
import numpy as np
J={'torso':(None,(0,14.9,0),(0,14.9,0)),'waist':(None,(0,14.9,0),(0,14.9,0)),'head':('torso',(0,19.5,-.1),(0,19.5,-.1))}
for s,k in((1,'L'),(-1,'R')):
    J['hood'+k]=('torso',(3.4*s,18.6,0),(3.4*s,18.6,0))
    for n,p,c in(('uarm','torso',(3.6,18.5,0)),('farm','uarm'+k,(4.1,15.4,0)),('thigh','waist',(1.5,12.2,0)),('shin','thigh'+k,(1.95,8.3,0)),('foot','shin'+k,(2.15,2.0,0))):
        c=(c[0]*s,)+c[1:]; J[n+k]=(p,c,c)
J['shield']=('farmL',(5.0,13.4,0),(0,0,0))
for n in('rifle','saber'): J[n]=('farmR',(-4.2,10.85,0),(0,0,0))
J['blade']=('saber',(0,0,0),(0,0,0)); J['jet']=('torso',(0,14.9,0),(0,14.9,0)); J['bazooka']=('torso',(.9,16.6,-3.9),(0,0,0))
J['nose']=('torso',(0,14.9,0),(0,14.9,0))      # 변신 형태에서만 보이는 기수 (크시 건담 노즈콘). 몸통 좌표: 엎드리면 +y 가 앞
for i in range(6): s=1 if i<3 else -1; j=i%3; J['funnel%d'%i]=('torso',(s*(1.1+.75*j),17.6-.55*j,-3.0-.35*j),(0,0,0))
for s,k in((1,'L'),(-1,'R')): J['wing'+k]=('torso',(1.2*s,17.8,-2.4),(1.2*s,17.8,-2.4))
ORDER=['torso','waist','head','hoodL','hoodR','uarmL','uarmR','farmL','farmR','thighL','thighR','shinL','shinR','footL','footR','shield','rifle','saber','blade','bazooka']+['funnel%d'%i for i in range(6)]+['jet','wingL','wingR','nose']
BODYPARTS=['torso','waist','hoodL','hoodR','wingL','wingR']
HAND=(-4.2,10.85,0)
RACK_R=dict(p='waist',at=(-.9,13.2,-2.9),r=(90,0,10)); RACK_B=dict(r=(-80,0,8)); SHOULDER=dict(at=(-3.5,20.7,.8),r=(0,0,0)); SHOULDER_K=dict(at=(-3.5,21.0,-.1),r=(-8,0,0))
part('foot',True); B(F,(2.15,.8),(0,.3),(1.8,4.6))      # 자세의 발 높이 계산용
def poses(RIGHT,LEFT,FUN):
    hold=dict(RIGHT['stand']['rifle'])
    for k,u,f in(('mega',(14,0,-34),(-38,0,0)),('mega_k',(26,0,-40),(-30,0,0))): RIGHT[k]=dict(RIGHT['stand'],uarmR=dict(r=u),farmR=dict(r=f),rifle=dict(hold))
    for k in('stand','idle','arm_a','arm_b','mega','mega_k'): q=dict(RIGHT[k]); q['saber']=dict(r=(62,0,0)); q['blade']=dict(); RIGHT['m'+k]=q      # 격투기를 늘 들고 다니는 기체
    for i in range(6):
        s=1 if i<3 else -1; j=i%3; FUN['stow']['funnel%d'%i]=dict(r=(-12,0,-s*(10+20*j)))
        FUN['launch']['funnel%d'%i]=dict(at=(s*(2.6+1.9*j),20.5-1.2*j,-5),r=(-12,0,-s*(14+22*j)))
WINGPOSE={0:(0,0),1:(-10,12),2:(0,-9)}      # 몸 변형별 날개 (앞뒤, 벌림)
CFG=dict(id='base',ns='ms')
