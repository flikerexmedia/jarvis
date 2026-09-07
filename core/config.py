from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "jarvis.db"

FCC_BASE_URL = "http://127.0.0.1:8082"
JARVIS_HOST = "127.0.0.1"
JARVIS_PORT = 8083

DATA_DIR.mkdir(parents=True, exist_ok=True)
