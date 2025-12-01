"""Utility functions for parsing query string parameters."""

from urllib.parse import parse_qs

def parse_query_params(query_string):
    """
    Convert raw query string (bytes) to a dictionary.
    Example:
        b'carrier=V444_1&mode=AIR'
        → {'carrier': 'V444_1', 'mode': 'AIR'}
    """
    if not query_string:
        return {}

    parsed = parse_qs(query_string.decode('utf-8'))
    return {k: v[0] for k, v in parsed.items()}

