import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

@dataclass
class Settings:
    api_key: str = ""
    ai_provider: str = "mock"
    ai_base_url: str = "http://localhost:11434"
    ai_model: str = "llama3.2:3b"
    ai_api_key: str = ""
    ai_timeout: float = 60
    allow_gmail_cloud_ai: bool = False
    gmail_test_subject: str = ""
    task_destination: str = "trello"
    google_sheet_url: str = ""
    trello_mode: str = "mock"
    trello_api_key: str = ""
    trello_token: str = ""
    trello_board_id: str = ""
    trello_list_id: str = ""
    label_high: str = ""
    label_medium: str = ""
    label_low: str = ""
    database_url: str = "sqlite:///./data/triage.db"

    @classmethod
    def from_env(cls):
        return cls(
            api_key=os.getenv("APP_API_KEY", ""),
            ai_provider=os.getenv("AI_PROVIDER", "mock").lower(),
            ai_base_url=os.getenv("AI_BASE_URL", "http://localhost:11434").rstrip("/"),
            ai_model=os.getenv("AI_MODEL", "llama3.2:3b"),
            ai_api_key=os.getenv("AI_API_KEY", ""),
            ai_timeout=float(os.getenv("AI_TIMEOUT", "60")),
            allow_gmail_cloud_ai=os.getenv("ALLOW_GMAIL_CLOUD_AI", "false").lower() == "true",
            gmail_test_subject=os.getenv("GMAIL_TEST_SUBJECT",""),
            task_destination=os.getenv("TASK_DESTINATION","trello").lower(),
            google_sheet_url=os.getenv("GOOGLE_SHEET_URL",""),
            trello_mode=os.getenv("TRELLO_MODE", "mock").lower(),
            trello_api_key=os.getenv("TRELLO_API_KEY", ""),
            trello_token=os.getenv("TRELLO_TOKEN", ""),
            trello_board_id=os.getenv("TRELLO_BOARD_ID", ""),
            trello_list_id=os.getenv("TRELLO_LIST_ID", ""),
            label_high=os.getenv("TRELLO_LABEL_HIGH", ""),
            label_medium=os.getenv("TRELLO_LABEL_MEDIUM", ""),
            label_low=os.getenv("TRELLO_LABEL_LOW", ""),
            database_url=os.getenv("DATABASE_URL", "sqlite:///./data/triage.db"),
        )

    def validate(self):
        if not self.api_key or len(self.api_key) < 24:
            raise RuntimeError("Set APP_API_KEY to a random secret of at least 24 characters.")
        if self.ai_provider not in {"mock", "ollama", "openai-compatible", "grok", "groq"}:
            raise RuntimeError("Unknown AI_PROVIDER")
        if self.ai_provider == "grok" and (not self.ai_api_key or not self.ai_model or self.ai_base_url != "https://api.x.ai/v1"):
            raise RuntimeError("Grok requires an xAI key, a selected model and https://api.x.ai/v1.")
        if self.ai_provider == "groq" and (not self.ai_api_key or not self.ai_model or self.ai_base_url != "https://api.groq.com/openai/v1"):
            raise RuntimeError("Groq requires a Groq API key, selected model and official Groq base URL.")
        if self.task_destination not in {"trello","sheets"}:
            raise RuntimeError("Unknown TASK_DESTINATION")
        if self.trello_mode not in {"mock", "live"}:
            raise RuntimeError("Unknown TRELLO_MODE")
        if self.trello_mode == "live" and (self.ai_provider == "mock" or not all((self.trello_api_key, self.trello_token, self.trello_board_id, self.trello_list_id))):
            raise RuntimeError("Live Trello requires a real AI provider and all Trello credentials/IDs.")
