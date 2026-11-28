import numpy as np
from PIL import Image, ImageDraw
z=np.load('/mnt/user-data/uploads/COMP_5112_Research_Paper/data/patterns/strong_u5_256.npz')
r,c=(int(v) for v in z['shape'])
G=np.unpackbits(z['bits'],bitorder='big')[:r*c].reshape(r,c)[:72,:52]
s=24; sub=G[:40,:26]
im=Image.new('RGB',(sub.shape[1]*s,sub.shape[0]*s),'white'); d=ImageDraw.Draw(im)
for i in range(sub.shape[0]):
  for j in range(sub.shape[1]):
    d.rectangle([j*s,i*s,(j+1)*s-1,(i+1)*s-1],fill=(20,18,40) if sub[i,j] else (255,255,255),outline=(170,170,180))
im.save('backgrid.png')
p=Image.open('/mnt/user-data/uploads/COMP_5112_Research_Paper/print/picture_portrait.png').convert('RGB')
W,H=p.size; w=int(H*5/7); x0=(W-w)//2
p.crop((x0,0,x0+w,H)).resize((750,1050)).save('board.png',quality=90)
