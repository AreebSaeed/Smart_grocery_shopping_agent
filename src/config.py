import os
from pathlib import Path
from dotenv import load_dotenv

# Base Directory paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Load environment variables from .env file
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# File Paths
PRODUCTS_FILE = DATA_DIR / "products.csv"
RECIPES_FILE = DATA_DIR / "recipes.json"
SUBSTITUTIONS_FILE = DATA_DIR / "substitutions.csv"
CONSUMPTION_NORMS_FILE = DATA_DIR / "consumption_norms.json"

# API Keys and Models
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
DEFAULT_LLM_PROVIDER = os.getenv(
    "DEFAULT_LLM_PROVIDER", "offline" if os.getenv("VERCEL") == "1" else "gemini"
).lower().strip()

# Default Application Parameters
DEFAULT_BUDGET = 5000.0  # PKR
DEFAULT_FAMILY_SIZE = 4
DEFAULT_DAYS = 3
DEFAULT_DIETARY_OPTIONS = ["vegetarian", "vegan", "halal", "gluten-free", "dairy-free"]

# Input Guardrail Bounds and Thresholds
MIN_BUDGET_PER_PERSON_PER_DAY_PKR: float = 90.0
MIN_ABSOLUTE_BUDGET_PKR: float = 150.0
MAX_ABSOLUTE_BUDGET_PKR: float = 500_000.0

MIN_FAMILY_SIZE: int = 1
MAX_FAMILY_SIZE: int = 30

MIN_PLANNING_DAYS: int = 1
MAX_PLANNING_DAYS: int = 60

MAX_PROMPT_LENGTH: int = 1000
MAX_ITEM_NAME_LENGTH: int = 80
MAX_ITEMS_PER_LIST: int = 50

MAX_REQUEST_BODY_BYTES: int = 64 * 1024  # 64 KB
MAX_POP_SIZE: int = 100
MAX_GENERATIONS: int = 100


