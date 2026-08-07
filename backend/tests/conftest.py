import os
import sys
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "test-only-secret-with-more-than-32-characters")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
BACKEND_ROOT = str(Path(__file__).resolve().parents[1])
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)
