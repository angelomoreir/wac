"""
Configuration settings for QCS - QuantumCare Suite
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
LOGS_DIR = BASE_DIR / "logs"
BACKUPS_DIR = BASE_DIR / "backups"
DATABASE_DIR = BASE_DIR / "database"

# Create directories if they don't exist
for directory in [LOGS_DIR, BACKUPS_DIR, DATABASE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Application settings"""
    APP_NAME: str = "QCS - QuantumCare Suite"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = f"sqlite+aiosqlite:///{DATABASE_DIR}/qcs.db"
    DATABASE_PATH: str = str(DATABASE_DIR / "qcs.db")
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production-qcs-2024"
    API_KEY: str = "qcs-api-key-2024"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = str(LOGS_DIR / "qcs.log")
    
    # Backups
    BACKUP_DIR: str = str(BACKUPS_DIR)
    MAX_BACKUP_FILES: int = 10
    
    # Cleanup paths (Windows)
    TEMP_PATHS: list = [
        os.environ.get("TEMP", "C:\\Windows\\Temp"),
        os.environ.get("TMP", "C:\\Windows\\Temp"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp"),
        "C:\\Windows\\Temp",
        "C:\\Windows\\Prefetch",
    ]
    
    # Browser cache paths
    BROWSER_CACHE_PATHS: dict = {
        "chrome": os.path.join(os.environ.get("LOCALAPPDATA", ""), 
                               "Google\\Chrome\\User Data\\Default\\Cache"),
        "edge": os.path.join(os.environ.get("LOCALAPPDATA", ""), 
                             "Microsoft\\Edge\\User Data\\Default\\Cache"),
        "firefox": os.path.join(os.environ.get("APPDATA", ""), 
                                "Mozilla\\Firefox\\Profiles"),
    }
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
