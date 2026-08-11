"""
backend/config.py
-----------------
Central configuration loaded from environment variables.
All IBM Cloud credentials are read here — never hardcoded.
"""

import os
from functools import lru_cache


class Settings:
    """
    Application settings.  Values come from environment variables so the same
    Docker image can be promoted from local → IBM Cloud Code Engine without
    rebuilding.
    """

    # ── IBM watsonx.ai ─────────────────────────────────────────────────────
    IBM_API_KEY: str = os.getenv("IBM_API_KEY", "")
    WATSONX_PROJECT_ID: str = os.getenv("WATSONX_PROJECT_ID", "")
    WATSONX_URL: str = os.getenv(
        "WATSONX_URL", "https://us-south.ml.cloud.ibm.com"
    )
    WATSONX_API_VERSION: str = os.getenv("WATSONX_API_VERSION", "2024-01-11")
    GRANITE_MODEL_ID: str = os.getenv(
        "GRANITE_MODEL_ID", "ibm/granite-13b-instruct-v2"
    )

    # ── IBM IAM token endpoint ──────────────────────────────────────────────
    IAM_TOKEN_URL: str = "https://iam.cloud.ibm.com/identity/token"

    # ── IBM Cloudant ────────────────────────────────────────────────────────
    CLOUDANT_URL: str = os.getenv("CLOUDANT_URL", "")
    CLOUDANT_APIKEY: str = os.getenv("CLOUDANT_APIKEY", "")

    # Cloudant database names
    DB_FIELDS: str = "fields"
    DB_SENSOR_READINGS: str = "sensor_readings"
    DB_SALINITY_REPORTS: str = "salinity_reports"
    DB_CROP_RECOMMENDATIONS: str = "crop_recommendations"
    DB_IRRIGATION_PLANS: str = "irrigation_plans"
    DB_ALERTS: str = "alerts"
    DB_FARMERS: str = "farmers"

    # ── IBM Cloud Object Storage ────────────────────────────────────────────
    COS_BUCKET: str = os.getenv("COS_BUCKET", "salinity-assets")
    COS_ENDPOINT: str = os.getenv(
        "COS_ENDPOINT",
        "https://s3.us-south.cloud-object-storage.appdomain.cloud",
    )
    COS_APIKEY: str = os.getenv("COS_APIKEY", "")
    COS_SERVICE_INSTANCE_ID: str = os.getenv("COS_SERVICE_INSTANCE_ID", "")

    # ── App settings ────────────────────────────────────────────────────────
    APP_NAME: str = "Smart Salinity Advisor"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Allowed CORS origins — comma-separated list in env
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
        ).split(",")
        if o.strip()
    ]

    # ── Agent settings ──────────────────────────────────────────────────────
    # How many background refresh cycles per hour per field (default: 4 = every 15 min)
    AGENT_REFRESH_RATE_PER_HOUR: int = int(
        os.getenv("AGENT_REFRESH_RATE_PER_HOUR", "4")
    )

    # ── Demo / simulation flags ─────────────────────────────────────────────
    # When True, sensor readings are generated from demo_sensor_data.py
    # rather than read from Cloudant.  Set to False when real IoT is wired up.
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() == "true"

    # ── Salinity alert thresholds ───────────────────────────────────────────
    ALERT_CRITICAL_EC: float = float(os.getenv("ALERT_CRITICAL_EC", "8.0"))
    ALERT_WARNING_EC: float = float(os.getenv("ALERT_WARNING_EC", "4.0"))
    ALERT_DEDUP_HOURS: int = int(os.getenv("ALERT_DEDUP_HOURS", "24"))

    # ── LLM generation parameters ───────────────────────────────────────────
    LLM_MAX_NEW_TOKENS: int = int(os.getenv("LLM_MAX_NEW_TOKENS", "512"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.5"))
    LLM_TOP_P: float = float(os.getenv("LLM_TOP_P", "0.9"))
    LLM_REQUEST_TIMEOUT: int = int(os.getenv("LLM_REQUEST_TIMEOUT", "30"))

    # ── Computed helpers ────────────────────────────────────────────────────
    @property
    def watsonx_generation_url(self) -> str:
        return (
            f"{self.WATSONX_URL}/ml/v1/text/generation"
            f"?version={self.WATSONX_API_VERSION}"
        )

    @property
    def is_ibm_configured(self) -> bool:
        """True if the minimum IBM credentials are present."""
        return bool(self.IBM_API_KEY and self.WATSONX_PROJECT_ID)

    @property
    def is_cloudant_configured(self) -> bool:
        return bool(self.CLOUDANT_URL and self.CLOUDANT_APIKEY)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the singleton Settings instance (cached after first call)."""
    return Settings()


# Module-level convenience alias used by most modules:
#   from config import settings
settings = get_settings()
