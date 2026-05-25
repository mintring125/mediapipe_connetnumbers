import json
import os
from datetime import datetime
from typing import List, Dict

RECORDS_FILE = "game_records.json"

def load_records() -> List[Dict]:
    """저장된 전체 게임 기록을 불러옵니다."""
    if not os.path.exists(RECORDS_FILE):
        return []
    try:
        with open(RECORDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_record(username: str, level_id: int, control_mode: str, status: str, elapsed_time: float, stars: int, mistakes: int) -> None:
    """새로운 게임 플레이 기록을 저장합니다."""
    records = load_records()
    mode_str = "양손" if control_mode == "hands" else "코"
    new_record = {
        "username": username,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "level_id": level_id,
        "control_mode": mode_str,
        "status": status,
        "elapsed_time": round(elapsed_time, 1),
        "stars": stars,
        "mistakes": mistakes
    }
    records.append(new_record)
    try:
        with open(RECORDS_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Failed to save record: {e}")

def clear_records() -> None:
    """모든 기록을 삭제합니다."""
    try:
        if os.path.exists(RECORDS_FILE):
            os.remove(RECORDS_FILE)
    except Exception as e:
        print(f"Failed to clear records: {e}")
