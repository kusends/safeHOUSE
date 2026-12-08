# safeHOUSE – automatic license plate recognition for a gated area

safeHOUSE is a prototype access-control system: a camera at the gate takes a photo of a car,
two YOLOv8 models find the license plate and read its characters, and the result is checked
against a database of registered vehicles and written to an access log.

> **Status:** in development. The recognition pipeline and the database logging work.
> The web interface and the laser barrier controller are planned and not implemented yet.

## How it works

```
photo ──► YOLOv8 #1: find the plate ──► crop ──► YOLOv8 #2: detect each character
                                                  │
                         sort characters left → right, join into plate text
                                                  │
                     SQLite: registered vehicle? ──► detection_logs (registered / unregistered)
```

1. **Plate detection** – YOLOv8n trained to find the license plate in a full photo.
2. **Character recognition (OCR)** – a second YOLOv8n treats every letter and digit as an object
   class; detected characters are sorted by their x coordinate to build the plate string.
3. **Access log** – the plate is looked up in the `vehicles` table and every pass is stored in
   `detection_logs` with its status and photo path.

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

# recognize a test photo and write the result to the log
python backend/backend.py

# inspect what is stored
cd database && python check_db.py
```

`backend.py` expects the UC3M-LP test images in `ai_processing/UC3M-LP/`.
To train the models yourself, convert the dataset to YOLO format with
`ai_processing/scripts/labels2yolo.py`.

## Project structure

```
ai_processing/scripts/   recognition pipeline (ai_engine.py) and dataset conversion
ai_processing/cfg/runs/  trained weights, metrics and plots for both models
backend/                 recognition + database logging
database/                schema creation and inspection scripts
frontend/                web interface (planned)
laser_controllers/       barrier/laser control over serial (planned)
```

## Tech stack

Python · Ultralytics YOLOv8 · OpenCV · SQLite
