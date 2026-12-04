# Take B for an SSO Performance legato item: bow changes, phrase-arc CC1 with CC11 moving along, small variation.
# usage: leg_ab.py in.txt out.txt seed   (prints a summary line)
import sys,re,uuid,random,math
src,dst,seed=sys.argv[1],sys.argv[2],int(sys.argv[3])
lines=open(src).read().split('\n')
if any(l.startswith('TAKE') for l in lines): print('SKIP already has takes'); sys.exit(0)
s=lines.index('<SOURCE MIDI'); e=next(i for i in range(s,len(lines)) if lines[i]=='>')
ev=[];t=0;i=s+1;head=[];tail=[]
while i<e:
  L=lines[i];p=L.split()
  if p and p[0] in('E','e'):
    t+=int(p[1]);shape=None
    if i+1<e and lines[i+1].startswith('ENV'): shape=lines[i+1];i+=1
    ev.append([t,int(p[2],16),int(p[3],16),int(p[4],16),shape])
  elif not ev: head.append(L)
  else: tail.append(L)
  i+=1
end_evt=ev.pop()
TPQ=int(next(h for h in head if h.startswith('HASDATA')).split()[2])
rnd=random.Random(seed)
ons={};notes=[]
for x in ev:
  t,st,a,b,_=x
  if st&0xF0==0x90 and b>0: ons[a]=x
  elif st&0xF0 in(0x80,0x90) and a in ons: notes.append([ons.pop(a),x])
notes.sort(key=lambda n:n[0][0])
# phrases: a new one when the next note does not overlap or starts with a phrase attack (vel <= 15)
phr=[];cur=[]
for k,n in enumerate(notes):
  if cur and (n[0][0]>=cur[-1][1][0] or n[0][3]<=15): phr.append(cur);cur=[]
  cur.append(n)
if cur: phr.append(cur)
QN=lambda q:round(q*TPQ)
ms2t=lambda ms,bpm=72:ms/ (60000/bpm)*TPQ
bows=0
for P in phr:
  last=P[0][0][0]
  for k,(on,off) in enumerate(P):
    if k==0: continue
    el=(on[0]-last)/TPQ; dur=(off[0]-on[0])/TPQ
    if (el>=6 and dur>=0.75) or el>=10:
      on[3]=86;bows+=1;last=on[0];bow=True
    else:
      on[3]=max(20,min(84,on[3]+rnd.randint(-4,4)));bow=False
    prev_on,prev_off=P[k-1]
    if prev_off[0]>on[0]:
      ov=45 if bow else rnd.uniform(40,75)
      prev_off[0]=on[0]+round(ov/833*TPQ)
# dynamics per phrase
cc=lambda num:[x for x in ev if x[1]==0xB0 and x[2]==num]
c1=cc(1);c11=cc(11)
def val_at(lst,t,default):
  v=default
  for x in lst:
    if x[0]<=t: v=x[3]
    else: break
  return v
spans=[]
for P in phr:
  a=P[0][0][0];b=max(n[1][0] for n in P)
  win=[x for x in c1 if a-QN(0.1)<=x[0]<=b] or [[a,0xB0,1,val_at(c1,a,64)]]
  mx=max(x[3] for x in win); tpk=next(x[0] for x in win if x[3]==mx)
  m11=sum(x[3] for x in c11 if a<=x[0]<=b)/max(1,len([x for x in c11 if a<=x[0]<=b])) if any(a<=x[0]<=b for x in c11) else val_at(c11,a,127)
  L=b-a
  tpk=min(max(tpk,a+0.25*L),a+0.85*L) if L>0 else a
  Lq=L/TPQ; depth=min(30,max(8,4*Lq))
  peak=max(20,mx-10); v0=max(8,round(peak-depth)); v1=max(8,round(peak-0.8*depth))
  spans.append((a,b,tpk,v0,peak,v1,m11,Lq))
def removable(x):
  return x[1]==0xB0 and x[2] in(1,11) and any(sp[0]-QN(0.25)<=x[0]<=sp[1] for sp in spans)
ev=[x for x in ev if not removable(x)]
ENV='ENV 1 0 0'
for a,b,tp,v0,vp,v1,m11,Lq in spans:
  pre=a-QN(0.18);t=pre;first=True
  pts=[]
  while t<=b:
    if t<=a: v=v0
    elif t<=tp: x=(t-a)/max(1,tp-a); v=v0+(vp-v0)*math.sin(x*math.pi/2)
    else: x=(t-tp)/max(1,b-tp); v=vp-(vp-v1)*(1-math.cos(x*math.pi/2))
    pts.append((round(t),v)); t+=QN(0.5)
  pts.append((b,v1))
  for k,(t,v) in enumerate(pts):
    ev.append([t,0xB0,1,max(1,min(127,round(v))),ENV])
    e11=min(127,round(m11-0.4*(vp-v)))
    if k==0: e11=round((0.6 if Lq>=4 else 0.8)*e11)
    ev.append([t,0xB0,11,max(1,e11),ENV])
ev.sort(key=lambda x:(x[0],0 if x[1]==0xB0 else (1 if x[1]&0xF0==0x80 or (x[1]&0xF0==0x90 and x[3]==0) else 2)))
out=[];last=0
for t,st,a,b,shape in ev+[end_evt]:
  out.append(f"E {t-last} {st:02x} {a:02x} {b:02x}");last=t
  if shape: out.append(shape)
newsrc=['<SOURCE MIDI']+[h for h in head if not h.startswith('POOLEDEVTS')]+out+[re.sub(r'\{.*\}','{%s}'%str(uuid.uuid4()).upper(),x) if x.startswith('GUID') else x for x in tail]+['>']
name=next(L for L in lines[:s] if L.startswith('NAME ')).split('"')[1]
item=[(f'NAME "{name} (A original)"' if L.startswith('NAME ') and k<s else L) for k,L in enumerate(lines)]
take=['TAKE SEL',f'NAME "{name} (B arcos+dinamica)"','VOLPAN 1 0 1 -1','SOFFS 0 0','PLAYRATE 1 1 0 -1 0 0.0025','CHANMODE 0','GUID {%s}'%str(uuid.uuid4()).upper()]+newsrc
item=item[:e+1]+take+item[e+1:]
open(dst,'w',newline='\n').write('\n'.join(item))
print(f"{name}: notes {len(notes)} phrases {len(phr)} bows {bows}")
