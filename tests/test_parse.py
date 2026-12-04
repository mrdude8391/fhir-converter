"""Tests for app/core/parse.py: turning raw HL7 text into a message and reading values from it."""

from pathlib import Path

import hl7
import pytest

from app.core.errors import ConversionError, ErrorCode
from app.core.parse import get_value, parse_message

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.fixture
def raw_adt() -> str:
    """The raw text of the inpatient ADT^A01 sample, exactly as stored on disk (\\n line endings)."""
    return (SAMPLES / "adt_a01_inpatient.hl7").read_text()


@pytest.fixture
def adt(raw_adt):
    """The same sample, already parsed."""
    return parse_message(raw_adt)


# --- parse_message: line endings -------------------------------------------------------


@pytest.mark.parametrize(
    "separator",
    ["\n", "\r\n", "\r"],
    ids=["unix-newline", "windows-crlf", "hl7-standard-cr"],
)
def test_all_segments_survive_any_line_ending(raw_adt, separator):
    raw = raw_adt.replace("\n", separator)
    message = parse_message(raw)
    assert [str(segment[0]) for segment in message] == ["MSH", "EVN", "PID", "PV1"]


def test_leading_and_trailing_whitespace_is_ignored(raw_adt):
    message = parse_message("\n\n  " + raw_adt + "  \n\n")
    assert str(message.segment("PID")[3]) == "100234^^^SAMPLE_HOSP^MR"


# --- parse_message: invalid input ------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    ["", "   \n  ", "hello world", "PID|1||100234", "MSH", "MSH|", "MSH|^"],
    ids=[
        "empty",
        "whitespace-only",
        "not-hl7",
        "no-msh-segment",
        "msh-name-only",
        "msh-field-separator-only",
        "msh-partial-encoding-chars",
    ],
)
def test_malformed_input_raises_malformed_message(raw):
    with pytest.raises(ConversionError) as error:
        parse_message(raw)
    assert error.value.code == ErrorCode.MALFORMED_MESSAGE
    assert isinstance(error.value.detail, str)  # the API handler JSON-serializes it


def test_missing_msh_says_so_in_the_detail():
    with pytest.raises(ConversionError, match="MSH segment"):
        parse_message("PID|1||100234")


@pytest.mark.parametrize("raw", ["MSH", "MSH|", "MSH|^~\\"])
def test_truncated_msh_says_so_in_the_detail(raw):
    with pytest.raises(ConversionError, match="truncated"):
        parse_message(raw)


def test_minimal_complete_msh_header_parses():
    message = parse_message("MSH|^~\\&")
    assert str(message.segment("MSH")[0]) == "MSH"


# These two fake a library failure, because the header check now stops every input we
# know of before hl7.parse sees it. They cover the try/except as a safety net.


def test_library_parse_error_becomes_malformed_message_and_keeps_its_cause(monkeypatch):
    def fail(_):
        raise hl7.ParseException("boom")

    monkeypatch.setattr(hl7, "parse", fail)
    with pytest.raises(ConversionError) as error:
        parse_message("MSH|^~\\&|A")
    assert error.value.code == ErrorCode.MALFORMED_MESSAGE
    assert isinstance(error.value.__cause__, hl7.ParseException)


def test_library_index_error_becomes_malformed_message_not_a_500(monkeypatch):
    def fail(_):
        raise IndexError("string index out of range")

    monkeypatch.setattr(hl7, "parse", fail)
    with pytest.raises(ConversionError) as error:
        parse_message("MSH|^~\\&|A")
    assert error.value.code == ErrorCode.MALFORMED_MESSAGE
    assert isinstance(error.value.__cause__, IndexError)


# --- get_value -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("PID.F3.R1.C1", "100234"),  # patient ID
        ("PID.F3.R1.C4", "SAMPLE_HOSP"),  # assigning authority
        ("PID.F5.R1.C1", "Testpatient"),  # family name
        ("PID.F7", "19850412"),  # birth date
        ("MSH.F9.R1.C1", "ADT"),  # message type, MSH numbering quirk handled
        ("MSH.F10", "MSG00001"),  # control ID
        ("PV1.F19", "V0001001"),  # visit number
    ],
)
def test_get_value_returns_filled_fields(adt, path, expected):
    assert get_value(adt, path) == expected


@pytest.mark.parametrize(
    "path",
    [
        "PID.F4",  # field exists but is empty
        "PID.F99",  # past the end of the segment
        "PID.F3.R1.C9",  # component past the end
        "PID.F3.R9.C1",  # repetition that doesn't exist
        "OBX.F5",  # segment not in the message
    ],
)
def test_get_value_returns_none_when_missing(adt, path):
    assert get_value(adt, path) is None


def test_get_value_unescapes_hl7_escape_sequences():
    message = parse_message("MSH|^~\\&|A|B\rPID|1||1^^^X||O\\T\\Brien^Pat")
    assert get_value(message, "PID.F5.R1.C1") == "O&Brien"


def test_get_value_rejects_a_malformed_path(adt):
    with pytest.raises(ValueError):
        get_value(adt, "garbage path")
