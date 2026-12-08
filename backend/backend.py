"""Command-line check: recognize one photo and write the result to the access log."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "backend"))
sys.path.append(str(ROOT / "ai_processing" / "scripts"))
from ai_engine import process_image  # noqa: E402

import db  # noqa: E402


def main(photo_path):
    plate_text = process_image(photo_path)
    with db.connect() as conn:
        result = db.log_detection(conn, plate_text, photo_path)
    if plate_text:
        print(f"Added. Number: {plate_text}, Status: {result['match_status']}")
    else:
        print("License plate not found, logged as unreadable")


if __name__ == "__main__":
    default_photo = ROOT / "ai_processing" / "UC3M-LP" / "test" / "00000.jpg"
    main(sys.argv[1] if len(sys.argv) > 1 else str(default_photo))
