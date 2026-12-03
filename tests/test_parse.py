"""Tests for app/core/parse.py: turning raw HL7 text into a message and reading values from it."""

from pathlib import Path

import pytest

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
    ["", "hello world", "PID|1||100234"],
    ids=["empty", "not-hl7", "no-msh-segment"],
)
def test_malformed_input_raises_malformed_message(raw):
    with pytest.raises(ValueError, match=r"^MALFORMED_MESSAGE: "):
        parse_message(raw)


def test_malformed_error_keeps_the_original_cause():
    with pytest.raises(ValueError) as error:
        parse_message("hello world")
    assert error.value.__cause__ is not None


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
