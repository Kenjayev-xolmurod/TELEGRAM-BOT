import os
from typing import Optional

# Bot configuration
TOKEN: Optional[str] = os.getenv("BOT_TOKEN", "..")

# Logging configuration
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# Bot settings
BOT_USERNAME: Optional[str] = os.getenv("BOT_USERNAME")
ADMIN_IDS: list = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]

# Performance settings
MAX_CONNECTIONS: int = int(os.getenv("MAX_CONNECTIONS", "100"))
REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "30"))