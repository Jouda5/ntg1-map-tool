"""V19 synthetic inputs retain explicitly supplied unassigned footer bytes."""
from street_section_fixtures import synthetic_cases as previous_cases


def synthetic_cases():
    cases = previous_cases()
    for c in cases:
        c['input']['footer_bytes'] = bytes(range(32)).hex()
    return cases
