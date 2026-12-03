"""An explicit test-data exception for a single approved clock-duration field.

Not a std time type, output normalizer or timeout renderer. A caller must name
literal COMPLETE prefix/suffix bytes for the approved field; no automatic
number finding, program-name substitution or diagnostic interpretation occurs.
"""
from typing import NamedTuple


class DurationField(NamedTuple):
    """Literal surrounding bytes identify one canonical nonnegative int64 field."""
    prefix: bytes
    suffix: bytes


def equal(actual: bytes, expected: bytes, field: DurationField | None = None) -> bool:
    """Compare every byte unless an explicit duration field is supplied.

    With that field, both messages must have exactly the declared surrounding
    bytes and a canonical decimal int64 in the sole intervening slot. All other
    numbers, names, words, counters, newlines and streams remain exact.
    """
    if field is None:
        return actual == expected
    if not field.prefix or not field.suffix:
        return False

    def duration(message: bytes) -> bool:
        if not message.startswith(field.prefix) or not message.endswith(field.suffix):
            return False
        start, stop = len(field.prefix), len(message) - len(field.suffix)
        if stop <= start:
            return False
        digits = message[start:stop]
        return (len(digits) <= 19 and digits.isdigit()
                and (digits == b'0' or not digits.startswith(b'0'))
                and int(digits) <= 9223372036854775807)

    return duration(actual) and duration(expected)
