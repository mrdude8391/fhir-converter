"""FastAPI entry point. Run with: uvicorn app.main:app --reload"""
from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.router import v1_router
from app.logging_config import setup_logging
from app.settings import settings


def create_app() -> FastAPI:
    setup_logging(settings.log_level)
    app = FastAPI(
        title="HL7 v2 to FHIR Converter",
        version="0.1.0",
        description="Converts HL7 v2 messages into FHIR R4 transaction Bundles.",
    )
    register_error_handlers(app)
    app.include_router(v1_router)

    @app.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {"message": "API is running"}

    return app


app = create_app()
