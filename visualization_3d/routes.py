from pathlib import Path

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse

from .volume import demo_response, process_volume

router = APIRouter()
module_root = Path(__file__).resolve().parent


@router.get("/viewer")
def viewer():
    return FileResponse(module_root / "templates" / "viewer.html")


@router.get("/viewer.js")
def viewer_script():
    return FileResponse(module_root / "static" / "viewer.js", media_type="text/javascript")


@router.get("/demo")
def example_volume():
    return demo_response()


@router.post("/volume")
def volume(scan: UploadFile, mask: UploadFile | None = None):
    return process_volume(scan, mask)
