from fastapi.testclient import TestClient
import sys
from pathlib import Path
from PIL import Image
import io,base64
import re
import json

project_root=Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0,str(project_root))

from app import app

client=TestClient(app)
assert client.get('/').status_code==200
demo=client.get('/mri-demo')
assert demo.status_code==200
mapping=re.search(r'const rows=(\[.*?\]), embedded=true',demo.text,re.S)
assert mapping
rows=json.loads(mapping.group(1))
assert len(rows)==26 and len({row['sha'] for row in rows})==26
assert {row['id'] for row in rows}==set(range(1,27))
assert all(len(row['xyz'])==3 for row in rows)
assert client.get('/demo').status_code==404
assert client.get('/viewer').status_code==200
assert client.get('/viewer.js').status_code==200
assert client.post('/volume').status_code==422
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
