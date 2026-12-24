"""Intentionally imperfect code for demonstrating CodePilot's static rules.

This file is inspected as text and is never imported or executed by CodePilot.
"""


def remember(value, cache=[]):
    """Demonstrate a mutable default argument."""
    cache.append(value)
    return cache


def parse_number(raw):
    """Demonstrate a broad exception handler."""
    try:
        return int(raw)
    except:
        return None


def is_missing(value):
    """Demonstrate equality comparison with None."""
    return value == None
