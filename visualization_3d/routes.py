from pathlib import Path

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse

from .volume import process_volume

router = APIRouter()
module_root = Path(__file__).resolve().parent


@router.get("/viewer")
def viewer():
    return FileResponse(module_root / "templates" / "viewer.html", headers={"Cache-Control": "no-cache"})


@router.get("/viewer.js")
def viewer_script():
    return FileResponse(
        module_root / "static" / "viewer.js",
        media_type="text/javascript",
        headers={"Cache-Control": "no-cache"},
    )


@router.post("/volume")
def volume(scan: UploadFile, mask: UploadFile | None = None):
    return process_volume(scan, mask)
