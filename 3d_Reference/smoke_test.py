from fastapi.testclient import TestClient
from app import app
from pathlib import Path
from PIL import Image
import io,base64,sys
client=TestClient(app)
assert client.get('/').status_code==200
assert client.post('/predict',files={'file':('bad.jpg',b'bad')}).status_code==400
for file in sys.argv[1:]:
    path=Path(file)
    resp=client.post('/predict',files={'file':(path.name,path.read_bytes())})
    assert resp.status_code==200,resp.text[:200]
    data=resp.json()
    assert len(data['images'])==3 and abs(sum(data['scores'].values())-100)<.01
    for img in data['images']:
        Image.open(io.BytesIO(base64.b64decode(img.split(',')[1]))).verify()
    print(path.name,data['label'],data['confidence'])
