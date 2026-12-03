"""Central configuration: models, RAG settings, secrets, and fixed replies."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# override=True so .env always wins over stale variables in the shell
load_dotenv(BASE_DIR / ".env", override=True)

# Models
MODEL = "gpt-5.4-mini"
EMBED_MODEL = "text-embedding-3-small"  # 1536 dimensions
REASONING_EFFORT = "low"
MAX_OUTPUT_TOKENS = 800  # includes reasoning tokens

# RAG
MAX_CHUNK = 800         # max characters per chunk
CHUNK_OVERLAP = 100
MATCH_COUNT = 3         # chunks returned per search
MIN_SIMILARITY = 0.3    # chunks below this score are ignored
MAX_HISTORY = 10        # messages kept per chat
MAX_TOOL_ROUNDS = 3     # max agent tool calls per message

# Knowledge source
POLICIES_FILE = BASE_DIR / "policies.txt"
SOURCE_NAME = "policies.txt"

# Secrets
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_TELEGRAM_ID = os.getenv("ADMIN_TELEGRAM_ID", "")

# Set by the server, never by the model
BUSINESS_ID = int(os.getenv("BUSINESS_ID", "1"))

# Fixed replies (Egyptian Arabic, shown to customers)
NO_ANSWER_REPLY = "للأسف معنديش المعلومة دي، ممكن تكلّم العيادة مباشرةً 🙏"
ERROR_REPLY = "حصلت مشكلة، جرّب تاني كمان شوية"
