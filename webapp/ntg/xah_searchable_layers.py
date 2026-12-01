"""Layer frames for use by the original database range mapper."""
from .core import demand
from .xah_layers import encode_xah_layers


def encode_searchable_xah_layers(sections, *, omitted=()):
    """Write layer frames whose populated sections have an L1 search anchor."""
    sections = tuple(tuple(rows) for rows in sections)
    frames = encode_xah_layers(sections, omitted=omitted)
    for rows in sections:
        demand(rows[0].count > 0 or not any(row.count for row in rows[1:]),
               'A section with higher-layer ranges needs a nonempty L1 range')
    return frames
