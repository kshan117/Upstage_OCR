import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _get_data_file() -> Path:
    env_path = os.getenv("DATA_FILE_PATH")
    if env_path:
        return Path(env_path)
    if os.getenv("VERCEL"):
        return Path("/tmp/expenses.json")
    return Path(__file__).parent.parent / "data" / "expenses.json"


def load_expenses() -> list:
    f = _get_data_file()
    if not f.exists():
        return []
    return json.loads(f.read_text(encoding="utf-8"))


def save_expenses(data: list) -> None:
    f = _get_data_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def append_expense(item: dict) -> dict:
    item["id"] = str(uuid.uuid4())
    item["created_at"] = datetime.now(timezone.utc).isoformat()
    data = load_expenses()
    data.append(item)
    save_expenses(data)
    return item
