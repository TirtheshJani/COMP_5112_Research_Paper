import numpy as np, json
z=np.load('/mnt/user-data/uploads/COMP_5112_Research_Paper/data/patterns/strong_u5_256.npz')
r,c=(int(v) for v in z['shape'])
T=np.unpackbits(z['bits'],bitorder='big')[:r*c].reshape(r,c)
G=T[:72,:52]
tab={}
for i in range(68):
  for j in range(48):
    k=G[i:i+5,j:j+5].tobytes(); assert k not in tab; tab[k]=(i,j)
# piece front R3 C2 -> rows 20..29, cols 10..19 -> G rows 21..30, G cols 31..40
blk=G[21:31,31:41]
turn=1
seen=np.rot90(blk,turn)
# window in seen at (2,3)
y,x=2,3
w=seen[y:y+5,x:x+5]
res=[]
for k in range(4):
  p=tab.get(np.rot90(w,-k).tobytes()); res.append(p)
print('rotations',res)
# misread
w2=w.copy(); w2[2,1]^=1
print('misread',[tab.get(np.rot90(w2,-k).tobytes()) for k in range(4)])
# nearest distance of w2 to any table window under any turn
best=99
for kb,(i,j) in tab.items():
  a=np.frombuffer(kb,np.uint8).reshape(5,5)
  for k in range(4):
    d=int((np.rot90(a,k)!=w2).sum())
    if (i,j)!=res[[i for i in range(4) if res[i]][0]] or True: pass
    best=min(best,d) if not ((i,j)==tuple(res[1] or (0,0)) ) else best
print('nearest other',best)
json.dump({'seen':seen.tolist(),'win':[y,x],'w':w.tolist(),'rot':[None if p is None else list(p) for p in res],'flip':[2,1]},open('data.json','w'))
print(seen)
