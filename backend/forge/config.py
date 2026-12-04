import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def data_dir() -> Path:
    return Path(os.getenv("FORGE_DATA_DIR") or "./data").resolve()
