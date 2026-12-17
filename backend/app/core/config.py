from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent


def get_project_root() -> Path:
    return BASE_DIR


class Settings(BaseSettings):
    app_name: str = "Mushroom Farm API"
    debug: bool = True
    database_url: str = f"sqlite:///{BASE_DIR.parent / 'backend.db'}"
    secret_key: str = "change-me"
    api_prefix: str = "/api"
    host: str = "127.0.0.1"
    port: int = 8000
    supabase_url: str | None = None
    supabase_read_key: str | None = None
    supabase_sensor_table: str = "environment_readings"
    supabase_monitoring_view: str = "mushroom_monitoring_view"
    supabase_image_bucket: str = "mushroom-images"
    esp32_stream_url: str | None = None
    mushroom_detector_model_path: Path | None = None
    mushroom_background_detector_model_path: Path | None = None
    contamination_detector_model_path: Path | None = None
    camera_marker_pixels: float | None = None
    camera_reference_size_cm: float = 10.0
    temperature_min_c: float = 18.0
    temperature_max_c: float = 30.0
    humidity_min_percent: float = 70.0
    humidity_max_percent: float = 95.0
    camera_stale_minutes: int = 15
    alert_cooldown_minutes: int = 60
    ai_provider: str | None = None
    ai_api_key: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 20.0
    fcm_project_id: str | None = None
    fcm_client_email: str | None = None
    fcm_private_key: str | None = None

    class Config:
        env_file = BASE_DIR.parent.parent / ".env"


settings = Settings()
