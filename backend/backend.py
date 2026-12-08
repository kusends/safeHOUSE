import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "ai_processing" / "scripts"))
from ai_engine import process_image  # noqa: E402

DB_PATH = ROOT / "database" / "safehouse.db"

def log_to_database(plate_text, img_path):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM vehicles WHERE license_plate = ?", (plate_text,))
    vehicle = cursor.fetchone()

    if vehicle:
        match_status = 'registered'
        vehicle_id = vehicle[0]
    else:
        match_status = 'unregistered'
        vehicle_id = None

    cursor.execute("""
        INSERT INTO detection_logs 
        (checkpoint_id, user_id, direction, recognized_plate, vehicle_id, match_status, photo_path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (1, 1, 'in', plate_text, vehicle_id, match_status, img_path))

    conn.commit()
    conn.close()
    print(f"Added. Number: {plate_text}, Status: {match_status}")

if __name__ == "__main__":
    test_photo = str(ROOT / "ai_processing" / "UC3M-LP" / "test" / "00000.jpg")
    
    recognized_text = process_image(test_photo)
    
    if recognized_text:
        log_to_database(recognized_text, test_photo)
    else:
        print("License plate not found")
