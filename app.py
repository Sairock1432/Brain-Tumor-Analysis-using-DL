from pathlib import Path
from io import BytesIO
from base64 import b64encode
from threading import Lock
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.responses import FileResponse
from PIL import Image
import joblib
from inference import explain, render
from volume import router as volume_router

root=Path(__file__).resolve().parent
bundle=joblib.load(root/'MRI_v2.joblib')
lock=Lock()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

@app.get("/")
def home():
    return FileResponse(root/'index.html')

def encode(image):
    buf=BytesIO()
    image.save(buf,format="PNG")
    return "data:image/png;base64,"+b64encode(buf.getvalue()).decode()

@app.post("/predict")
def predict(file: UploadFile):
    data=file.file.read(10*1024**2+1)
    if len(data)>10*1024**2:
        raise HTTPException(413,"Maximum image size is 10 MB.")
    try:
        with Image.open(BytesIO(data),formats=["JPEG","PNG"]) as img:
            if min(img.size)<32 or max(img.size)>4096 or img.width*img.height>8000000 or getattr(img,'n_frames',1)!=1:
                raise ValueError()
            image=img.convert("L")
    except (OSError,ValueError,Image.DecompressionBombError,SyntaxError):
        raise HTTPException(400,"Choose a single JPG or PNG, 32–4096 pixels per side, up to 8 megapixels.")
    with lock:
        label,scores,delta=explain(image,bundle)
        original,heat,overlay,limit=render(image,delta)
    return dict(model='SVM V2',confidence=scores[label],label=label,scores=scores,limit=limit,images=list(map(encode,[original,heat,overlay])))

app.include_router(volume_router)

@app.get('/viewer')
def viewer():
    return FileResponse(root/'viewer.html')

@app.get('/viewer.js')
def viewer_script():
    return FileResponse(root/'viewer.js',media_type='text/javascript')
