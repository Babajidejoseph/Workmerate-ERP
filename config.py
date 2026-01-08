"""
Workmerate ERP Suite - Configuration Module

Centralized configuration management for the application.
All environment variables and settings are accessed through this module.
"""

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)


@dataclass(frozen=True)
class TwilioConfig:
    """Twilio API configuration settings."""
    account_sid: str
    auth_token: str
    whatsapp_number: str
    typing_indicator_url: str = "https://messaging.twilio.com/v2/Indicators/Typing.json"


@dataclass(frozen=True)
class OpenAIConfig:
    """OpenAI API configuration settings."""
    api_key: str
    base_url: str
    model: str
    max_tokens: int


@dataclass(frozen=True)
class AppConfig:
    """Application-level configuration settings."""
    debug: bool
    knowledge_dir: str
    receipts_dir: str
    database_path: str
    logo_path: Optional[str]


class Settings:
    """
    Application settings container.
    
    Provides type-safe access to all configuration values.
    Validates required environment variables on initialization.
    """
    
    def __init__(self):
        self._validate_required_env_vars()
        
        self.twilio = TwilioConfig(
            account_sid=os.environ.get("TWILIO_ACCOUNT_SID", ""),
            auth_token=os.environ.get("TWILIO_AUTH_TOKEN", ""),
            whatsapp_number=os.environ.get("TWILIO_WHATSAPP_NUMBER", ""),
        )
        
        self.openai = OpenAIConfig(
            api_key=os.environ.get("OPENAI_API_KEY", ""),
            base_url=os.environ.get("OPENAI_BASE_URL", "http://app.ai-grid.io:4000/v1"),
            model=os.environ.get("OPENAI_MODEL", "openai/gpt-oss-20b"),
            max_tokens=int(os.environ.get("OPENAI_MAX_TOKENS", "2500")),
        )
        
        self.app = AppConfig(
            debug=os.environ.get("DEBUG", "false").lower() == "true",
            knowledge_dir=os.environ.get("KNOWLEDGE_DIR", "knowledge"),
            receipts_dir=os.environ.get("RECEIPTS_DIR", "receipts"),
            database_path=os.environ.get("DATABASE_PATH", "workmerate.db"),
            logo_path=os.environ.get("LOGO_PATH"),
        )
    
    def _validate_required_env_vars(self) -> None:
        """Validate that all required environment variables are set."""
        required_vars = [
            "TWILIO_ACCOUNT_SID",
            "TWILIO_AUTH_TOKEN", 
            "OPENAI_API_KEY",
        ]
        missing = [var for var in required_vars if not os.environ.get(var)]
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}"
            )


# Singleton instance for global access
settings = Settings()
