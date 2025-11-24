"""
Configuration management for Billing Service
"""
from typing import List
from pydantic import ConfigDict, field_validator
from pydantic_settings import BaseSettings
import json


class Settings(BaseSettings):
    """Application settings"""
    
    # Application Configuration
    APP_NAME: str = "BillFusion Billing Service"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    
    # Database Configuration
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_ECHO: bool = False
    
    # Redis Configuration
    REDIS_URL: str
    REDIS_PASSWORD: str = ""
    REDIS_MAX_CONNECTIONS: int = 10
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8000"
    ]
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    # Auth Service Integration
    AUTH_SERVICE_URL: str = "http://localhost:8000"
    AUTH_SERVICE_TIMEOUT: int = 10
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    
    # Monitoring
    PROMETHEUS_ENABLED: bool = True
    METRICS_PORT: int = 9091
    
    # Calculation Settings
    MAX_TRIPS_PER_CALCULATION: int = 1000
    MAX_CALCULATION_RETRIES: int = 3
    
    # Payout Settings
    PAYOUT_GENERATION_DAY: int = 5
    DEFAULT_PAYOUT_CURRENCY: str = "INR"
    
    # Feature Flags
    ENABLE_SURGE_PRICING: bool = True
    ENABLE_INCENTIVES: bool = True
    ENABLE_SUGGESTIONS: bool = True
    
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )
    
    @field_validator("CORS_ORIGINS", "ALLOWED_HOSTS", mode="before")
    @classmethod
    def parse_json_list(cls, v):
        """Parse JSON string to list"""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [v]
        return v
    
    @property
    def database_url_async(self) -> str:
        """Get async database URL"""
        return self.DATABASE_URL
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.ENVIRONMENT == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.ENVIRONMENT == "production"


# Global settings instance
settings = Settings()
