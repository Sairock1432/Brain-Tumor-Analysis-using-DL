import numpy as np
from sklearn.metrics.pairwise import euclidean_distances
def transform(raw,hog,mirror=False):
    a=raw.reshape(-1,48,48)
    h=hog.reshape(-1,12,12,9)
    if mirror:
        a=a[:,:,::-1]
        h=h[:,:,::-1,:][:,:,:,[0,8,7,6,5,4,3,2,1]]
    asym=np.abs(a-a[:,:,::-1])
    return [z.reshape(len(a),-1).copy() for z in (a,h,asym)]

def kernel(raw,hog,bundle):
    refs=bundle['refs']
    def calc(mirror):
        xs=transform(raw,hog,mirror)
        a,h,s=[euclidean_distances(x,f,squared=True)/den for x,f,den in zip(xs,refs,bundle['scale'])]
        return np.exp(-(.85*(.35*a+.65*h)+.15*s))
    return (calc(False)+calc(True))*.5
