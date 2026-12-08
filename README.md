# safeHOUSE – automatic license plate recognition for a gated area

safeHOUSE is a prototype access-control system: a camera at the gate takes a photo of a car,
two YOLOv8 models find the license plate and read its characters, the plate is checked against
a database of registered vehicles, and the gate's laser/barrier module is switched on for
allowed cars. Every pass is written to an access log that guards see in a web dashboard.

## How it works

```
photo ──► YOLOv8 #1: find the plate ──► crop ──► YOLOv8 #2: detect each character
                                                  │
                         sort characters left → right, join into plate text
                                                  │
                     SQLite: registered vehicle? ──► detection_logs (registered / unregistered)
                                                  │
                          active vehicle ──► laser/barrier ON for 5 s (serial)
```

1. **Plate detection** – YOLOv8n trained to find the license plate in a full photo.
2. **Character recognition (OCR)** – a second YOLOv8n treats every letter and digit as an object
   class; detected characters are sorted by their x coordinate to build the plate string.
3. **Access log** – the plate is looked up in the `vehicles` table and every pass is stored in
   `detection_logs` with its status and photo path. Flagged vehicles are logged but denied.
4. **Gate hardware** – for an allowed car the laser/barrier module gets `ON`, and `OFF`
   after 5 seconds, over a serial port (see `laser_controllers/laser_control.py`).
5. **Web dashboard** – a FastAPI backend serves a page where a guard uploads a camera photo,
   sees the recognized plate and the decision, registers vehicles and watches the live log.

## Results

Both models were trained on the [UC3M-LP](https://github.com/ramajoballester/UC3M-LP) dataset
(YOLOv8n, 10 epochs, image size 320). Validation metrics after the last epoch:

| Model | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| Plate detection | 0.972 | 0.860 | 0.914 | 0.628 |
| Character recognition | 0.922 | 0.889 | 0.940 | 0.700 |

Plate detection on validation images:

![Plate detection predictions](ai_processing/cfg/runs/detect/lp_model-3/val_batch0_pred.jpg)

Character recognition on cropped plates:

![OCR predictions](ai_processing/cfg/runs/detect/ocr_model/val_batch0_pred.jpg)

Training curves: [plate model](ai_processing/cfg/runs/detect/lp_model-3/results.png) ·
[OCR model](ai_processing/cfg/runs/detect/ocr_model/results.png)

## Database

SQLite schema (`database/init_db.py`): `users` (guards and admins), `checkpoints` (gates and cameras),
`owners`, `vehicles` (plate, owner, active/flagged) and `detection_logs`.

## Getting started

```bash
pip install -r requirements.txt

# create the database (database/safehouse.db)
cd database && python init_db.py && cd ..

# start the web dashboard and API, then open http://127.0.0.1:8000
uvicorn backend.app:app --reload
```

Interactive API docs are at http://127.0.0.1:8000/docs.

| Endpoint | What it does |
|---|---|
| `POST /api/recognize` | Upload a photo (`photo`, `direction` = in/out), get the plate and access decision |
| `GET /api/logs` | Latest passes from the access log |
| `GET /api/vehicles` | Registered vehicles |
| `POST /api/vehicles` | Register a vehicle (`license_plate`, `brand_model`, `status` = active/flagged) |

Command-line check without the web part:

```bash
python backend/backend.py path/to/photo.jpg
cd database && python check_db.py   # print everything stored in the database
```

### Laser / barrier hardware

The microcontroller listens on a serial port for `ON` / `OFF` lines and answers `OK ON` / `OK OFF`.
Set the port before starting the server:

```bash
export SAFEHOUSE_SERIAL_PORT=/dev/ttyUSB0   # Windows: set SAFEHOUSE_SERIAL_PORT=COM3
```

Without this variable the system runs in simulation mode and just prints the commands.

### Training

To train the models yourself, download [UC3M-LP](https://github.com/ramajoballester/UC3M-LP) and
convert it to YOLO format with `ai_processing/scripts/labels2yolo.py`.

## Project structure

```
ai_processing/scripts/   recognition pipeline (ai_engine.py) and dataset conversion
ai_processing/cfg/runs/  trained weights, metrics and plots for both models
backend/app.py           FastAPI app: API + serves the dashboard
backend/db.py            SQLite queries (logging, vehicles)
backend/backend.py       command-line recognition of one photo
database/                schema creation and inspection scripts
frontend/index.html      guard dashboard (HTML + vanilla JS)
laser_controllers/       laser/barrier control over serial
```

## Tech stack

Python · Ultralytics YOLOv8 · OpenCV · FastAPI · SQLite · pyserial · HTML/JS
