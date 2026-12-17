"""Shared name heuristic; identifiers can still require human review."""
import re


def identifier(name):
    words = re.sub(r'([a-z])([A-Z])', r'\1_\2', name).lower()
    return words == 'id' or words.endswith(('_id', ' id', '.id')) or words.endswith('identifier')
