import sys
from pathlib import Path
project_root=Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0,str(project_root))

import SimpleITK as s,numpy as np,zipfile,io,json,struct,tempfile
from fastapi import FastAPI
from fastapi.testclient import TestClient
from visualization_3d.routes import router
app=FastAPI()
app.include_router(router)
c=TestClient(app)
def decode(resp):
    assert resp.status_code==200,resp.text[:120]
    n=struct.unpack('<I',resp.content[:4])[0]
    return json.loads(resp.content[4:4+n]),resp.content[4+n:]
with tempfile.TemporaryDirectory() as t:
    a=np.arange(12*32*32,dtype=np.int16).reshape(12,32,32)
    m=np.zeros(a.shape,'uint8');m[2:6,3:13,10:20]=1
    def nif(arr,x=0):
        im=s.GetImageFromArray(arr);im.SetSpacing((1,1,2));im.SetOrigin((x,0,0))
        f=Path(t)/'data.nii.gz';s.WriteImage(im,str(f));return ('data.nii.gz',f.read_bytes())
    scan=nif(a);mask=nif(m)
    def post(scan,mask=None):
        return c.post('/volume',files={'scan':scan,**({'mask':mask} if mask else {})})
    meta,data=decode(post(scan,mask))
    assert meta['volume']==.8 and data[a.size:]==m.tobytes()
    assert not decode(post(scan))[0]['mask']
    assert post(scan,nif(m,10)).status_code==400
    assert post(scan,nif(m*2)).status_code==400
    import pydicom as p
    from pydicom.uid import generate_uid,MRImageStorage,ExplicitVRLittleEndian
    study,series=generate_uid(),generate_uid()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for i in reversed(range(12)):
            d=p.Dataset();d.file_meta=p.dataset.FileMetaDataset()
            d.file_meta.TransferSyntaxUID=ExplicitVRLittleEndian
            d.SeriesInstanceUID=series;d.StudyInstanceUID=study;d.SOPClassUID=MRImageStorage;d.SOPInstanceUID=generate_uid()
            d.Rows=d.Columns=32;d.SamplesPerPixel=1;d.Modality='MR';d.PixelRepresentation=1
            d.PhotometricInterpretation='MONOCHROME2';d.BitsStored=d.BitsAllocated=16;d.HighBit=15
            d.ImageOrientationPatient=[1,0,0,0,1,0];d.ImagePositionPatient=[0,0,i*2];d.PixelSpacing=[1,1]
            d.PixelData=a[i].tobytes()
            stream=io.BytesIO();p.dcmwrite(stream,d,enforce_file_format=True)
            z.writestr(f'{i}.dcm',stream.getvalue())
    meta2,data2=decode(post(('MR.zip',buf.getvalue()),mask))
    assert data2==data and meta2==meta
    print('NIfTI, DICOM, mask alignment, volume and rejection tests passed',meta)
