"""Errors raised by the conversion pipeline. Knows nothing about HTTP."""
from enum import StrEnum


class ErrorCode(StrEnum):
    MALFORMED_MESSAGE = "MALFORMED_MESSAGE"
    UNSUPPORTED_TYPE = "UNSUPPORTED_TYPE"
    MISSING_PID3 = "MISSING_PID3"
    MISSING_OBX5 = "MISSING_OBX5"
    MAPPING_ERROR = "MAPPING_ERROR"
    FHIR_SERVER_5XX = "FHIR_SERVER_5XX"
    FHIR_TIMEOUT = "FHIR_TIMEOUT"
    FHIR_REJECTED = "FHIR_REJECTED"


class ConversionError(Exception):
    """A known failure while converting a message, tagged with an ErrorCode."""

    def __init__(self, code: ErrorCode, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
