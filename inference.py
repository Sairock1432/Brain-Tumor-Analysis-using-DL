from PIL import Image
from feat import extract
from variant import kernel
from threadpoolctl import threadpool_limits
from scipy.ndimage import gaussian_filter
from matplotlib import colormaps
import numpy as np

def classify(image,bundle):
    r,h=extract(image)
    model=bundle['model']
    with threadpool_limits(limits=2,user_api='blas'):
        k=kernel(r[None],h[None],bundle)
        label=str(model.predict(k)[0])
        scores={str(c):float(s*100) for c,s in zip(model.classes_,model.predict_proba(k)[0])}
    return label,scores

def explain(image,bundle):
    gray=image.convert('L')
    w,h=gray.size
    if min(w,h)<32 or max(w,h)>4096 or w*h>8000000:
        raise ValueError('Use 32–4096 pixels per side and up to 8 megapixels.')
    label,scores=classify(gray,bundle)
    model=bundle['model']
    j=list(model.classes_).index(label)
    fill=int(np.asarray(gray).mean())
    values=[]
    with threadpool_limits(limits=2,user_api='blas'):
        for start in range(0,256,64):
            batch=[]
            for n in range(start,start+64):
                i,c=divmod(n,16)
                im=gray.copy()
                im.paste(fill,(c*w//16,i*h//16,(c+1)*w//16,(i+1)*h//16))
                batch.append(extract(im))
            raw,grad=map(np.stack,zip(*batch))
            values.extend(scores[label]-model.predict_proba(kernel(raw,grad,bundle))[:,j]*100)
    return label,scores,np.array(values).reshape(16,16)

def render(image,delta):
    gray=image.convert('L')
    gray.thumbnail((1280,1280))
    a=np.asarray(gray)
    up=Image.fromarray(np.maximum(delta,0).astype('f')).resize(gray.size,Image.Resampling.BICUBIC)
    smooth=gaussian_filter(np.asarray(up),sigma=min(gray.size)*0.025)
    smooth=np.where(a>15,np.maximum(smooth,0),0)
    limit=max(1.0,float(smooth.max()))
    norm=smooth/limit
    rgb=colormaps['jet'](norm,bytes=True)[:,:,:3]
    alpha=np.clip(norm*1.5,0,.75)[:,:,None]
    overlay=(a[:,:,None]*(1-alpha)+alpha*rgb).astype('uint8')
    return gray,Image.fromarray(rgb),Image.fromarray(overlay),limit
