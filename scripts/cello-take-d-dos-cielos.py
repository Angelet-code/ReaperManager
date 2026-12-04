# Take D from take C's notes: cellist's bowing (1-2 notes per bow, anacrusis up, downbeat down), measured note shapes
# (bow-change notes start low and grow toward the next note; slurred notes barely dip; phrase-final notes fade),
# CC11 1:1 with CC1, a little more vibrato on long notes.
import sys,re,uuid,math
src,dst=sys.argv[1],sys.argv[2]
L=open(src).read().split('\n')
srcs=[i for i,x in enumerate(L) if x=='<SOURCE MIDI']
s=srcs[-1];e=next(i for i in range(s,len(L)) if L[i]=='>')
ev=[];t=0;head=[];tail=[];i=s+1
while i<e:
  p=L[i].split()
  if p and p[0] in('E','e'):
    t+=int(p[1]);sh=None
    if i+1<e and L[i+1].startswith('ENV'): sh=L[i+1];i+=1
    ev.append([t,int(p[2],16),int(p[3],16),int(p[4],16),sh])
  elif not ev: head.append(L[i])
  else: tail.append(L[i])
  i+=1
end_evt=ev.pop();TPQ=960
tk=lambda beat:round((68+beat-4)*TPQ)          # written beat counted from bar 18
ons={};notes=[]
for x in ev:
  t,st,a,b,_=x
  if st&0xF0==0x90 and b>0: ons[a]=x
  elif st&0xF0 in(0x80,0x90) and a in ons: notes.append([ons.pop(a),x])
notes.sort(key=lambda n:n[0][0])
# written plan: beat -> role. S = phrase start, B = new bow, L = slurred, end flags F = phrase-final, C = up-bow crescendo
PLAN={0:'S',1:'B',3:'L',4:'BF', 8:'S',10:'L',11:'BC',16:'B',17.5:'L',18:'B',20:'B',21:'L',22:'B',23.5:'L',24:'B',27:'B',28:'BF',
      40:'S',40.5:'L',41.5:'B',42:'LF', 44:'S',45:'L',45.5:'BF', 56:'S',57.5:'L',58:'B',59:'L',60:'B',61:'BC',62:'LCF'}
role={}
for on,off in notes:
  b=on[0]/TPQ+4-68
  k=min(PLAN,key=lambda x:abs(x-b))
  if abs(k-b)>0.2: sys.exit(f'unmatched note at beat {b:.2f}')
  role[id(on)]=PLAN[k]
for k,(on,off) in enumerate(notes):
  r=role[id(on)]
  if r.startswith('S'): continue
  on[3]=80 if r.startswith('B') else max(40,min(60,on[3]))
  if k>0:
    p_on,p_off=notes[k-1]
    if p_off[0]>on[0]: p_off[0]=on[0]+round((45 if r.startswith('B') else 60)/833*TPQ)
# phrase arcs (same macro line as B/C, written in beats)
PH=[(0,4.8,7,62,92,70),(8,25.6,32,64,110,76),(40,42.4,43.5,62,90,72),(44,46.4,48,60,88,66),(56,60,64,66,102,74)]
def arc(b):
  for b0,bp,b1,v0,vp,v1 in PH:
    if b0-0.2<=b<=b1+0.1:
      if b<=b0: return v0
      if b<=bp: x=(b-b0)/(bp-b0);return v0+(vp-v0)*math.sin(x*math.pi/2)
      x=(b-bp)/max(.01,b1-bp);return vp-(vp-v1)*(1-math.cos(x*math.pi/2))
  return None
def shape(b):
  for on,off in notes:
    a=on[0]/TPQ+4-68;z=off[0]/TPQ+4-68
    if a<=b<z:
      r=role[id(on)];d=z-a;x=(b-a)/d;k=min(1,d/1.5)
      if 'F' in r:                                    # phrase-final: grow, then die away
        return k*(-10+16*math.sin(min(1,x/0.4)*math.pi/2)) if x<0.4 else k*(6-26*((x-0.4)/0.6)**1.3)
      start=-20 if r[0] in 'BS' else -4               # bow change re-attacks; a slur barely dips
      top=10 if 'C' in r else 4                       # up-bow crescendo grows more
      v=k*(start+(top-start)*math.sin(min(1,x/0.85)*math.pi/2))
      nxt=next((n2 for n2 in notes if n2[0][0]>on[0]),None)
      if nxt and role[id(nxt[0])][0]=='B' and (z-b)<0.25:   # the bow slows just before a change
        v-=10*(1-(z-b)/0.25)
      return v
  return 0
def inph(t):
  b=t/TPQ+4-68
  return any(b0-0.3<=b<=b1+0.1 for b0,_,b1,*_ in PH)
ev=[x for x in ev if not (x[1]==0xB0 and x[2] in(1,11) and inph(x[0]))]
# more vibrato inside long notes (>= 1.5 beats) after 30 % of the note
for on,off in notes:
  if (off[0]-on[0])/TPQ>=1.5:
    a=on[0]+0.3*(off[0]-on[0])
    for x in ev:
      if x[1]==0xB0 and x[2]==21 and a<=x[0]<off[0]: x[3]=min(70,x[3]+10)
ENV='ENV 1 0 0'
for b0,bp,b1,*_ in PH:
  t0=tk(b0-0.15);t1=tk(b1)
  pts=set(range(t0,t1,TPQ//8))|{t1}
  for on,off in notes:
    if t0<=on[0]<=t1: pts|={on[0],on[0]+1,on[0]+TPQ//16,off[0]-1}|{on[0]-TPQ//16*j for j in range(1,5)}
  for j,tt in enumerate(sorted(pts)):
    b=tt/TPQ+4-68;v=arc(b)
    if v is None: continue
    v=max(1,min(127,round(v+shape(b))))
    c11=min(127,v+19)
    if j==0: c11=round(0.6*c11)
    ev.append([tt,0xB0,1,v,ENV]);ev.append([tt,0xB0,11,c11,ENV])
ev.sort(key=lambda x:(x[0],0 if x[1]==0xB0 else (1 if x[1]&0xF0==0x80 or (x[1]&0xF0==0x90 and x[3]==0) else 2)))
out=[];last=0
for t,st,a,b,sh in ev+[end_evt]:
  out.append(f"E {t-last} {st:02x} {a:02x} {b:02x}");last=t
  if sh: out.append(sh)
newsrc=['<SOURCE MIDI']+[h for h in head if not h.startswith('POOLEDEVTS')]+out+[re.sub(r'\{.*\}','{%s}'%str(uuid.uuid4()).upper(),x) if x.startswith('GUID') else x for x in tail]+['>']
L=[('TAKE' if x=='TAKE SEL' else x) for x in L]
take=['TAKE SEL','NAME "01 Dos cielos (D arcos de la chelista)"','VOLPAN 1 0 1 -1','SOFFS 0 0','PLAYRATE 1 1 0 -1 0 0.0025','CHANMODE 0','GUID {%s}'%str(uuid.uuid4()).upper()]+newsrc
L=L[:e+1]+take+L[e+1:]
open(dst,'w',newline='\n').write('\n'.join(L))
print('notes',len(notes),'bow changes',sum(1 for on,_ in notes if on[3]==80),'phrase starts',sum(1 for on,_ in notes if role[id(on)]=='S'))
