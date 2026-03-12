# from pydantic_settings import BaseSettings
# from typing import Optional

# class Settings(BaseSettings):
#     DATABASE_URL: str = "sqlite:///./chatbot.db"
#     OLLAMA_MODEL: str = "llama3.1:8b"
#     OLLAMA_BASE_URL: str = "http://localhost:11434"
    
#     class Config:
#         env_file = ".env"

# settings = Settings()
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./chatbot.db"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Replace the class Config with model_config
    model_config = ConfigDict(env_file=".env")

settings = Settings()