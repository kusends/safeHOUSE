"""safeHOUSE web API.

Run from the project root:
    uvicorn backend.app:app --reload
then open http://127.0.0.1:8000
"""

import sqlite3
import sys
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "backend"))
sys.path.append(str(ROOT / "ai_processing" / "scripts"))
sys.path.append(str(ROOT / "laser_controllers"))

import db  # noqa: E402
import laser_control  # noqa: E402
from ai_engine import process_image  # noqa: E402

UPLOAD_DIR = ROOT / "backend" / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_TYPES = {"image/jpeg", "image/png"}
BARRIER_OPEN_SECONDS = 5

app = FastAPI(title="safeHOUSE", description="License plate access control")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


class VehicleIn(BaseModel):
    license_plate: str = Field(min_length=2, max_length=12)
    brand_model: str | None = None
    status: str = Field(default="active", pattern="^(active|flagged)$")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.post("/api/recognize")
async def recognize(photo: UploadFile = File(...), direction: str = Form("in")):
    if photo.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Upload a JPEG or PNG photo")
    if direction not in ("in", "out"):
        raise HTTPException(400, "direction must be 'in' or 'out'")

    suffix = ".png" if photo.content_type == "image/png" else ".jpg"
    saved = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    saved.write_bytes(await photo.read())

    plate_text = process_image(saved)
    with db.connect() as conn:
        result = db.log_detection(conn, plate_text, saved.relative_to(ROOT), direction)

    if result["access_granted"]:
        laser_control.pulse(BARRIER_OPEN_SECONDS)

    result["photo_url"] = f"/uploads/{saved.name}"
    return result


@app.get("/api/logs")
def logs(limit: int = 20):
    with db.connect() as conn:
        return db.recent_logs(conn, min(max(limit, 1), 200))


@app.get("/api/vehicles")
def vehicles():
    with db.connect() as conn:
        return db.list_vehicles(conn)


@app.post("/api/vehicles", status_code=201)
def create_vehicle(vehicle: VehicleIn):
    plate = vehicle.license_plate.replace(" ", "").upper()
    with db.connect() as conn:
        try:
            vehicle_id = db.add_vehicle(conn, plate, vehicle.brand_model, vehicle.status)
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"{plate} is already registered")
    return {"id": vehicle_id, "license_plate": plate}
