import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DATA = Path(os.getenv("DATA_DIR", ROOT / "data"))
ACCESS_KEY = os.getenv("APP_ACCESS_KEY", "").strip()
SALES_MODE = os.getenv("SALES_MODE", "demo")
WORKSPACE_ACCESS = "unconfigured"
if ACCESS_KEY:
    WORKSPACE_ACCESS = "keyed"
elif SALES_MODE == "demo" and os.getenv("ALLOW_SHARED_DEMO") == "true":
    WORKSPACE_ACCESS = "shared-demo"
    DATA = DATA / "shared-demo"
DATA.mkdir(parents=True, exist_ok=True)
LIVE = SALES_MODE == "live" and WORKSPACE_ACCESS == "keyed"
