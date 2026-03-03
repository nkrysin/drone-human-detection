import json
from pathlib import Path
from typing import Dict, Any
import os

SETTINGS_FILE = Path(__file__).parent / "runtime_settings.json"


def get_settings() -> Dict[str, Any]:
    """
    Читает настройки из JSON файла.
    Если файл не найден - возвращает defaults из .env
    """
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"[Settings] Failed to read {SETTINGS_FILE}: {e}")

    return {
        "USE_DB": os.getenv("USE_DB", "false").lower() == "true",
        "USE_TELEGRAM": os.getenv("USE_TELEGRAM", "false").lower() == "true",
        "USE_DISCORD": os.getenv("USE_DISCORD", "false").lower() == "true",
    }


def save_settings(settings: Dict[str, Any]) -> bool:
    try:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(settings, f, indent=2)
        print(f"[Settings] Saved to {SETTINGS_FILE}")
        return True
    except Exception as e:
        print(f"[Settings] Failed to save {SETTINGS_FILE}: {e}")
        return False


def get_setting(key: str, default: Any = None) -> Any:
    settings = get_settings()
    return settings.get(key, default)


def update_setting(key: str, value: Any) -> bool:
    settings = get_settings()
    settings[key] = value
    return save_settings(settings)