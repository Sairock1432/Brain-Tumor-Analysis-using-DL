from prediction import transform, kernel
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits
import numpy as np
def fit(raw,hog,y):
    refs=transform(raw,hog)
    b={'refs':refs,'scale':[2*np.var(x,axis=0).sum() for x in refs]}
    with threadpool_limits(limits=3,user_api='blas'):
        b['model']=SVC(C=10,kernel='precomputed',probability=True,random_state=42).fit(kernel(raw,hog,b),y)
    return b
