'''
To parse raw text into a HL7 message object. Does not know about FHIR.
'''
import hl7
from app.core.errors import ConversionError, ErrorCode

def _normalize(raw: str) -> str:
    """Fix line endings so every segment is separated by \r. Remove white spaces before and after each segment.
    Args: 
        raw: Raw text
    Returns:
        The normalized text
    """
    messages = raw.replace("\r\n", "\r").replace("\n", "\r").split("\r")
    messages = [m.strip() for m in messages]
    return "\r".join(messages) 
    
def parse_message(raw: str) -> hl7.Message:
    """Parse the normalized string to a HL7 message object
    Args:
        raw: Raw normalized string
    Returns:
        HL7 Message object
    Raises:
        ConversionError: If there is an error during parsing.
    """
    try:
        normalized = _normalize(raw)
        m = hl7.parse(normalized)
        return m
    except  hl7.ParseException as e:
        raise ConversionError(ErrorCode.MALFORMED_MESSAGE, e) from e

def get_value(message: hl7.Message, path: str) -> str | None:
    """Returns the specific value of a HL7 message given its path.
    
    Args:
        message: The HL7 message object.
        path: The path of the value that is requested.
    
    Returns:
        str: The value of the HL7 message object at the requested path.
        None: If there is no value at the mentioned path.
    
    """
    try:
        value = message[path]
        if value == '':
            return None
        return value
    except ValueError:
        # Malformed path
        raise
    except (KeyError, IndexError):
        return None
        
    
    