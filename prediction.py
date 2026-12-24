from PIL import Image
from threadpoolctl import threadpool_limits
from scipy.ndimage import gaussian_filter
from matplotlib import colormaps
from sklearn.metrics.pairwise import euclidean_distances
import numpy as np


def extract(image):
    im = image.convert("L")
    a = np.asarray(im.resize((96, 96), Image.Resampling.BILINEAR), dtype=np.float32)
    dy, dx = np.gradient(a)
    mag = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx) * (9 / np.pi) % 9
    low = angle.astype(int)
    frac = angle - low
    i, j = np.indices(a.shape)
    base = ((i // 8) * 12 + j // 8) * 9
    h = sum(
        np.bincount((base + (low + k) % 9).ravel(), weights=(mag * w).ravel(), minlength=1296)
        for k, w in enumerate([1 - frac, frac])
    ).reshape(12, 12, 9)
    h = np.sqrt(h / (h.sum(axis=2, keepdims=True) + 150))
    raw = np.asarray(im.resize((48, 48), Image.Resampling.BILINEAR), dtype=np.float32).ravel() / 255
    return raw, h.astype("f").ravel()


def transform(raw, hog, mirror=False):
    a = raw.reshape(-1, 48, 48)
    h = hog.reshape(-1, 12, 12, 9)
    if mirror:
        a = a[:, :, ::-1]
        h = h[:, :, ::-1, :][:, :, :, [0, 8, 7, 6, 5, 4, 3, 2, 1]]
    asym = np.abs(a - a[:, :, ::-1])
    return [z.reshape(len(a), -1).copy() for z in (a, h, asym)]


def kernel(raw, hog, bundle):
    refs = bundle["refs"]

    def calc(mirror):
        xs = transform(raw, hog, mirror)
        a, h, s = [
            euclidean_distances(x, f, squared=True) / den
            for x, f, den in zip(xs, refs, bundle["scale"])
        ]
        return np.exp(-(.85 * (.35 * a + .65 * h) + .15 * s))

    return (calc(False) + calc(True)) * .5


def classify(image, bundle):
    raw, hog = extract(image)
    model = bundle["model"]
    with threadpool_limits(limits=2, user_api="blas"):
        similarities = kernel(raw[None], hog[None], bundle)
        label = str(model.predict(similarities)[0])
        scores = {
            str(class_name): float(score * 100)
            for class_name, score in zip(model.classes_, model.predict_proba(similarities)[0])
        }
    return label, scores


def explain(image, bundle):
    gray = image.convert("L")
    width, height = gray.size
    if min(width, height) < 32 or max(width, height) > 4096 or width * height > 8000000:
        raise ValueError("Use 32–4096 pixels per side and up to 8 megapixels.")
    label, scores = classify(gray, bundle)
    model = bundle["model"]
    class_index = list(model.classes_).index(label)
    fill = int(np.asarray(gray).mean())
    values = []
    with threadpool_limits(limits=2, user_api="blas"):
        for start in range(0, 256, 64):
            batch = []
            for n in range(start, start + 64):
                row, column = divmod(n, 16)
                masked = gray.copy()
                masked.paste(
                    fill,
                    (
                        column * width // 16,
                        row * height // 16,
                        (column + 1) * width // 16,
                        (row + 1) * height // 16,
                    ),
                )
                batch.append(extract(masked))
            raw, gradients = map(np.stack, zip(*batch))
            values.extend(
                scores[label] - model.predict_proba(kernel(raw, gradients, bundle))[:, class_index] * 100
            )
    return label, scores, np.array(values).reshape(16, 16)


def render(image, delta):
    gray = image.convert("L")
    gray.thumbnail((1280, 1280))
    pixels = np.asarray(gray)
    upsampled = Image.fromarray(np.maximum(delta, 0).astype("f")).resize(
        gray.size, Image.Resampling.BICUBIC
    )
    smooth = gaussian_filter(np.asarray(upsampled), sigma=min(gray.size) * 0.025)
    smooth = np.where(pixels > 15, np.maximum(smooth, 0), 0)
    limit = max(1.0, float(smooth.max()))
    normalized = smooth / limit
    rgb = colormaps["jet"](normalized, bytes=True)[:, :, :3]
    alpha = np.clip(normalized * 1.5, 0, .75)[:, :, None]
    overlay = (pixels[:, :, None] * (1 - alpha) + alpha * rgb).astype("uint8")
    return gray, Image.fromarray(rgb), Image.fromarray(overlay), limit
