# MRI Studio | SVM V2

Use the files in this folder together. Do not mix them with the old SVM app. The model has already been trained. Keep the ZIP private because it contains training features. Use only de-identified inputs. This is an educational demo and cannot establish or exclude a diagnosis.

## Project structure

```text
.gitignore                      Generated files and local environment exclusions
README.md                       Setup, API, deployment and evaluation notes
app.py                         FastAPI application and prediction endpoint
prediction.py                  SVM features, kernel, classification and XAI
models/MRI_v2.joblib            Trained SVM V2 bundle (unchanged)
templates/index.html           2D upload and results UI
visualization_3d/               Independent 3D routes, volume logic and viewer
training/                       Training notebook, fit helper and evaluation CSVs
tests/                           Prediction and 3D volume smoke tests
requirements.txt                Shared runtime and test dependencies
render.yaml                     Render Blueprint; root app and dynamic PORT
run_project.bat                 Windows local launcher
```

The 2D flow is `app.py` → `prediction.py` → `models/MRI_v2.joblib`. The `/viewer` page retains NIfTI/DICOM volume upload and mask visualization; its old synthetic-example route was removed. The independent volume viewer is documented in `visualization_3d/README.md`.

After XAI results, the `/mri-demo` iframe shows the new synthetic 3D brain. It checks the uploaded file's SHA-256 locally against 26 illustrative mappings; matching non-No-Tumor predictions use manually assigned markers, and unmatched images use a stable example explicitly unrelated to the upload. No marker is shown for a No Tumor result. Marker positions are not AI localization, segmentation, or clinical findings. Rotation, zoom, and transparency controls are available. The uploaded file is not added to the project or retained by this illustrative viewer.

## Windows local app
Extract the archive and double-click `run_project.bat` to create the virtual environment if needed, install missing dependencies, start the local server, and open the app in your default browser. Use Python 3.11 or 3.12.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ in your browser. FastAPI serves `templates/index.html` on the same port. Stop a manual server with Ctrl+C, or close the minimized MRI Studio API window when started with the batch file. No Colab connection or API key is needed for local use. The frontend sends images one at a time. Each heatmap uses 256 masked samples and may take several seconds. To run the API smoke test with a JPG or PNG, use `.\venv\Scripts\python.exe tests\smoke_test.py path\to\image.png`; the 3D volume checks run with `.\venv\Scripts\python.exe tests\check_volume.py`. `httpx` is already declared in requirements.txt.

## Render
The root `render.yaml` defines a Python 3.12.10 web service, installs `requirements.txt`, binds Uvicorn to Render's `$PORT`, and uses `/` as its health check. It selects Render's free plan to avoid unexpected charges; free services sleep when idle and have limited memory. Large 3D uploads may require a larger plan.

The Render-provided `onrender.com` hostname is enabled; no custom domain, Cloudflare Tunnel, or Cloudflare Access is required. This is a public research demo. Do not upload identifiable patient data. MRI image uploads are processed in memory or temporary storage and are not retained. The UI states that this application is educational and cannot establish or exclude a diagnosis.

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
Open `training/SVM_V2_Complete.ipynb` in a new Colab CPU runtime. When prompted, upload the unmodified SVM_V2_App.zip. For optional training use the original Mars-Shot-X-Dataset--main.zip. The notebook can run separately from the local server.

## Evaluation
The packaged model was refit using the original retrained.zip features with the same V2 settings, random seed 42 and scikit-learn 1.8.0. Validation 786/826 and test 790/826. Internal image splits may share patients, and the test set has been inspected repeatedly. No independent clinical validation. The V2 model returned notumor on a synthetic glioma-like demo. Red areas indicate sensitivity to masking, not tumor boundaries. Only load trusted joblib files.
