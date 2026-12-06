import os
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = SERVER_DIR.parent


def _load_dotenv():
    # tiny .env reader so we don't need python-dotenv for 10 lines of config
    for path in (ROOT_DIR / ".env", SERVER_DIR / ".env"):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

DB_PATH = SERVER_DIR / os.getenv("DB_PATH", "nudge.db")
DATA_DIR = SERVER_DIR / "data"
WEB_DIST = ROOT_DIR / "web" / "dist"

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

# anything other than an explicit "0" keeps safe mode on
SAFE_MODE = os.getenv("SAFE_MODE", "1") != "0"
TEST_INBOX = os.getenv("TEST_INBOX", "")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b-instruct")
