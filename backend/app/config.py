import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = 100 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".zip",
}


load_dotenv(verbose=True, dotenv_path=BASE_DIR / ".env")
load_dotenv(verbose=True, dotenv_path=BASE_DIR / ".env.key")

DATABASE_URL = os.environ["DATABASE_URL"]
AGENT_KEY = os.environ["AGENT_KEY"]
FLOW_KEY = os.environ["FLOW_KEY"]
JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
JWT_EXPIRE_HOURS: int = int(os.environ["JWT_EXPIRE_HOURS"])
JWT_ALGORITHM = os.environ["JWT_ALGORITHM"]
AGENT_URL = os.environ["AGENT_URL"]
AGENT_MODEL = os.environ["AGENT_MODEL"]
