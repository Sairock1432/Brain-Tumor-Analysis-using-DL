import numpy as np
from PIL import Image
def extract(image):
    im=image.convert("L")
    a=np.asarray(im.resize((96,96),Image.Resampling.BILINEAR),dtype=np.float32)
    dy,dx=np.gradient(a)
    mag=np.hypot(dx,dy)
    angle=np.arctan2(dy,dx)*(9/np.pi)%9
    low=angle.astype(int)
    frac=angle-low
    i,j=np.indices(a.shape)
    base=((i//8)*12+j//8)*9
    h=sum(np.bincount((base+(low+k)%9).ravel(),weights=(mag*w).ravel(),minlength=1296)
          for k,w in enumerate([1-frac,frac])).reshape(12,12,9)
    h=np.sqrt(h/(h.sum(axis=2,keepdims=True)+150))
    raw=np.asarray(im.resize((48,48),Image.Resampling.BILINEAR),dtype=np.float32).ravel()/255
    return raw,h.astype('f').ravel()
