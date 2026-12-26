"""Settings shared by every agent. Values come from .env, so no secret lives in code."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "lab-data"
OUT = ROOT / "out"
APPROVED = OUT / "approved"
APPROVED.mkdir(parents=True, exist_ok=True)

MODE = os.getenv("LAB_MODE", "offline").lower()            # offline | online
DATASET = os.getenv("LAB_DATASET", "core").lower()          # core | capstone (Section 8.1)
MODEL = os.getenv("LAB_MODEL", "xai:grok-4.6")              # provider:model with tool calling
MAX_MODEL_CALLS = int(os.getenv("LAB_MAX_MODEL_CALLS", "30"))
MAX_TOOL_CALLS = int(os.getenv("LAB_MAX_TOOL_CALLS", "60"))
APP_URL = os.getenv("LAB_APP_URL", "http://localhost:5173/late-checkout")

# Section 8.5 production hardening (all optional)
CACHE = os.getenv("LAB_CACHE", "false").lower() == "true"
FALLBACK_MODEL = os.getenv("LAB_FALLBACK_MODEL", "").strip()
MODEL_TIMEOUT = int(os.getenv("LAB_MODEL_TIMEOUT", "60"))
MODEL_RETRIES = int(os.getenv("LAB_MODEL_RETRIES", "2"))
# Max completion tokens per call. 0 = provider default. Raise it for reasoning models whose
# reasoning + a large structured result (e.g. the Discovery object) can overrun the default and
# truncate the JSON tool call. Groq gpt-oss models need this; set LAB_MODEL_MAX_TOKENS in .env.
MODEL_MAX_TOKENS = int(os.getenv("LAB_MODEL_MAX_TOKENS", "0")) or None

# Dataset folders: the capstone reuses the same tools on a second feature.
SET = DATA / "capstone" if DATASET == "capstone" else DATA
