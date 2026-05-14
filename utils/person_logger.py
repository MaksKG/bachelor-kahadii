import json
import os
from datetime import datetime


class PersonLogger:
    def __init__(self, log_dir: str = "logs/peoples"):
        self.log_dir = log_dir
        self._last_status: dict[int, str] = {}

    def update(self, person_idx: int, status: str) -> None:
        if self._last_status.get(person_idx) == status:
            return
        self._last_status[person_idx] = status
        self._append_entry({
            "person": f"Person #{person_idx + 1}",
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": status,
        })

    def reset(self) -> None:
        self._last_status.clear()

    def _current_log_path(self) -> str:
        return os.path.join(self.log_dir, datetime.now().strftime("%Y-%m-%d") + ".json")

    def _append_entry(self, entry: dict) -> None:
        path = self._current_log_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        entries: list = []
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                try:
                    entries = json.load(f)
                except json.JSONDecodeError:
                    entries = []
        entries.append(entry)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
