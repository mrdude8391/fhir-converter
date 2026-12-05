"""App configuration, read from environment variables prefixed with CONVERTER_.

Example: CONVERTER_LOG_LEVEL=DEBUG uvicorn app.main:app --reload
"""
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CONVERTER_")

    # Logging threshold for the whole app.
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # IANA time zone applied to HL7 timestamps that carry no UTC offset.
    default_tz: str = "UTC"

    # FHIR Identifier.system used for PID-3 when the message gives no assigning authority (PID-3.4).
    fallback_patient_id_system: str = "http://example.org/fhir/patient-id"


settings = Settings()
