"""Local research viewer. Red is supplied annotation or synthetic example only."""
from pathlib import Path
import tempfile,zipfile,gzip,io,json,struct,shutil
import numpy as np
import SimpleITK as sitk
import pydicom
from scipy.ndimage import gaussian_filter
from fastapi import UploadFile, HTTPException, Response, APIRouter
from threading import Lock

router=APIRouter()
guard=Lock()
MB=1024**2
def check(ok,msg):
    if not ok: raise ValueError(msg)

def demo():
    return Response(Path(__file__).with_name('demo.bin').read_bytes(),media_type='application/octet-stream')

def dims(size):
    check(len(size)==3 and min(size)>=2 and max(size)<=1024 and np.prod(size,dtype=np.int64)<=40000000,'Use one 3D volume with up to 40 million voxels.')
def nifti(f,folder,stem):
    name=f.filename.lower()
    check(name.endswith(('.nii','.nii.gz')),'Expected a NIfTI .nii or .nii.gz file.')
    target=folder/(stem+'.nii')
    stream=gzip.GzipFile(fileobj=f.file,mode='rb') if name.endswith('.gz') else f.file
    with target.open('wb') as out:
        while True:
            block=stream.read(MB)
            if not block: break
            check(out.tell()+len(block)<=320*MB,'NIfTI exceeds 320 MB uncompressed.')
            out.write(block)
    with target.open('rb') as src:
        head=src.read(348)
        check(head[344:348]==b'n+1\0','Use single-file NIfTI-1.')
        order='<' if head[:4]==struct.pack('<I',348) else '>'
        check(max(struct.unpack_from(order+'hh',head,252))>0,'NIfTI needs a qform or sform for orientation.')
        check((head[123]&7)==2,'Specify spatial units in millimeters.')
    reader=sitk.ImageFileReader()
    reader.SetImageIO('NiftiImageIO')
    reader.SetFileName(str(target))
    reader.ReadImageInformation()
    dims(reader.GetSize())
    check(reader.GetNumberOfComponents()==1,'Select a scalar scan.')
    reader.SetOutputPixelType(sitk.sitkFloat32)
    return reader.Execute()

def dicom(f,folder):
    slices=[]
    with zipfile.ZipFile(f.file) as arc:
        files=[i for i in arc.infolist() if not i.is_dir() and not Path(i.filename).name.startswith('.') and '__MACOSX' not in i.filename and Path(i.filename).name.upper()!='DICOMDIR']
        check(2<=len(files)<=1024 and sum(i.file_size for i in files)<=320*MB,'Upload a ZIP with a single series, 2–1024 slices, up to 320 MB extracted.')
        for n,item in enumerate(files):
            check(item.file_size<=16*MB,'Oversized DICOM slice.')
            path=folder/f'{n}.dcm'
            with arc.open(item) as src,path.open('wb') as out: shutil.copyfileobj(src,out)
            ds=pydicom.dcmread(path,stop_before_pixels=True)
            check(ds.Modality=='MR' and int(getattr(ds,'NumberOfFrames',1))==1 and ds.SamplesPerPixel==1,'Expected single-frame MR slices.')
            pos=np.array(ds.ImagePositionPatient,float)
            orient=np.array(ds.ImageOrientationPatient,float)
            spacing=np.array(ds.PixelSpacing,float)
            uid=(ds.SeriesInstanceUID,ds.StudyInstanceUID,ds.Rows,ds.Columns)
            if n==0:
                dims((ds.Rows,ds.Columns,len(files)))
                first,axes,sp=uid,orient,spacing
                normal=np.cross(orient[:3],orient[3:])
            check(uid==first and np.allclose(orient,axes,atol=1e-4) and np.allclose(spacing,sp),'Use one series with consistent geometry.')
            slices.append((float(pos@normal),pos,str(path)))
    slices.sort(key=lambda row:row[0])
    gap=np.diff([s[0] for s in slices])
    check(gap.min()>0 and np.allclose(gap,np.median(gap),atol=.02) and np.allclose(np.diff([s[1] for s in slices],axis=0),gap[:,None]*normal,atol=.03),'Duplicates, gaps or tilted slice stack. Export a regular series.')
    return sitk.ReadImage([s[2] for s in slices],sitk.sitkFloat32,'GDCMImageIO')

def pack(a,m,spacing,example=False):
    z,y,x=a.shape
    meta=dict(size=[x,y,z],spacing=list(spacing),demo=example,mask=m is not None)
    if m is not None:
        check(m.any(),'The mask is empty.')
        count=int(m.sum())
        meta['volume']=None if example else round(count*float(np.prod(spacing))/1000,3)
        meta['slice']=int(m.sum(axis=(1,2)).argmax())
    # Pool mask separately to retain small marked regions at display resolution.
    rate=max(1,int(np.ceil(max(a.shape)/192)))
    def pool(v):
        if rate==1:return v
        for axis in range(3):v=np.maximum.reduceat(v,np.arange(0,v.shape[axis],rate),axis=axis)
        return v
    display=pool(a)
    meta['grid']=list(display.shape[::-1])
    meta['rate']=rate
    payload=json.dumps(meta).encode()
    return Response(struct.pack('<I',len(payload))+payload+display.tobytes()+(pool(m).astype('uint8').tobytes() if m is not None else b''),media_type='application/octet-stream',headers={'Cache-Control':'no-store'})

@router.get('/demo')
def example_volume():return demo()

@router.post('/volume')
def volume(scan:UploadFile,mask:UploadFile|None=None):
    try:
        with guard,tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            im=dicom(scan,path) if scan.filename.lower().endswith('.zip') else nifti(scan,path,'scan')
            m=None
            if mask is not None:
                seg=nifti(mask,path,'mask')
                check(im.GetSize()==seg.GetSize() and all(np.allclose(getattr(im,k)(),getattr(seg,k)(),rtol=0,atol=1e-4) for k in ['GetSpacing','GetOrigin','GetDirection']),'Mask grid, spacing, origin or orientation differs. Supply a mask registered to the same scan.')
                m=sitk.GetArrayFromImage(sitk.DICOMOrient(seg,'LPS'))
                check(np.isfinite(m).all() and np.all((m==0)|(m==1)),'Use a binary 0/1 tumor mask.')
                m=m>0
            im=sitk.DICOMOrient(im,'LPS')
            check(np.allclose(im.GetDirection(),np.eye(3).ravel(),atol=.01),'Oblique scan. Resample the scan and mask together to axis-aligned LPS before uploading.')
            a=sitk.GetArrayFromImage(im)
            check(np.isfinite(a).all(),'Non-finite scan intensities.')
            lo,hi=np.percentile(a.ravel()[::max(1,a.size//500000)],[1,99.8])
            check(hi>lo,'Insufficient image contrast.')
            a-=lo
            a*=255/(hi-lo)
            np.clip(a,0,255,out=a)
            return pack(a.astype('uint8'),m,im.GetSpacing())
    except ValueError as e:raise HTTPException(400,str(e)[:180])
    except Exception:raise HTTPException(400,'Cannot decode this scan. Use one standard MR series ZIP or a 3D NIfTI-1 file.')
