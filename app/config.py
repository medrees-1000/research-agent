"""Environment configuration. Import this before building models so .env is loaded."""

import os

from dotenv import load_dotenv

load_dotenv()

PLANNER_MODEL = os.getenv("PLANNER_MODEL", "claude-haiku-5-5")
RESEARCHER_MODEL = os.getenv("RESEARCHER_MODEL", "claude-haiku-5-5")
SYNTHESIZER_MODEL = os.getenv("SYNTHESIZER_MODEL", "claude-haiku-5-5")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "claude-sonnet-5-6")
SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "").strip()  # docker keeps stray spaces
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
