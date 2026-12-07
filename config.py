import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('GASTRO_DB', str(BASE_DIR / 'data' / 'gastro.db')))
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'qwen3:1.7b')
OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11434')
EMBED_MODEL = os.getenv('EMBED_MODEL', 'nomic-embed-text')
RESTAURANT_NAME = 'WOSCE Café'
RESTAURANT_TIMEZONE = 'Asia/Tbilisi'
OPENING_HOUR, CLOSING_HOUR, RESERVATION_DURATION = 12, 22, 90
DEMO_OFFLINE = os.getenv('DEMO_OFFLINE', '0') == '1'
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL","http://192.168.79.118:5000")