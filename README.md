# MRI Studio | SVM V2

Use the files in this folder together. Do not mix them with the old SVM app. The model has already been trained. Keep the ZIP private because it contains training features. Use only de-identified inputs. This is an educational demo and cannot establish or exclude a diagnosis.

## Windows local app
Extract the archive and double-click `run_project.bat` to create the virtual environment if needed, install missing dependencies, start the local server, and open the app in your default browser. Use Python 3.11 or 3.12.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ in your browser. FastAPI serves index.html on the same port. Stop a manual server with Ctrl+C, or close the minimized MRI Studio API window when started with the batch file. No Colab connection or API key is needed for local use. The frontend sends images one at a time. Each heatmap uses 256 masked samples and may take several seconds. To run optional API tests, install the TestClient dependency in the virtual environment with `.\venv\Scripts\python.exe -m pip install httpx2`, then run `.\venv\Scripts\python.exe smoke_test.py path\to\image.png`.

## Your own frontend
Use a same-origin proxy to the local server for /predict or serve the frontend from the same host and port. For a separate development server, configure the proxy in that frontend. Browser requests across origins need an explicitly allowed origin. Never put the joblib file or training data in a public frontend folder.

```js
async function analyze(file) {
  const form = new FormData()
  form.append("file", file)
  const res = await fetch("/predict", {method:"POST", body:form})
  const data = await res.json()
  if (!res.ok) throw new Error(JSON.stringify(data.detail))
  return data
}
```

POST /predict takes a multipart field named file (one JPEG or PNG, at most 10 MB, 32–4096 px per side, up to 8 MP). JSON keys are model, label, confidence, scores, limit and images. Scores and confidence are percentages. The three PNG data URLs in images are original grayscale, smoothed positive sensitivity and overlay, in order. Assign these URLs directly to img.src. Limit is the display maximum in percentage points. Blue may indicate a negative effect clipped to zero. Scores are uncalibrated for external clinical use.

## Colab
Open SVM_V2_Complete.ipynb in a new Colab CPU runtime. When prompted, upload the unmodified SVM_V2_App.zip. For optional training use the original Mars-Shot-X-Dataset--main.zip. The notebook can run separately from the local server.

## Evaluation
The packaged model was refit using the original retrained.zip features with the same V2 settings, random seed 42 and scikit-learn 1.8.0. Validation 786/826 and test 790/826. Internal image splits may share patients, and the test set has been inspected repeatedly. No independent clinical validation. The V2 model returned notumor on a synthetic glioma-like demo. Red areas indicate sensitivity to masking, not tumor boundaries. Only load trusted joblib files.
