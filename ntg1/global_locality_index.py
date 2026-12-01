"""Default mode-1 global locality index bytes and deterministic storage order.

Derived from the original immutable256-row collation table and executed key
producer. This does not establish alternate locale/engine policies or complete
lookup acceptance for arbitrary text/metadata profiles.
"""
from .core import demand
from .global_locality_writer import GlobalLocality,encode_global_localities

DEFAULT_WEIGHTS=bytes.fromhex("000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000002000000000000000000000002000000000000000000020000000200000002000e000e100e200e300e400e500e600e700e800e90000000000000000000000000000004100420043004400450046004700480049004a004b004c004d004e004f0050005100520053005400550056005700580059005a000000000000000000000000004100420043004400450046004700480049004a004b004c004d004e004f0050005100520053005400550056005700580059005a00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000410041004100410041455d005b0043004500450045004500490049004900490054484e004f004f004f004f004f4500005c005500550055005545590054485353410041004100410041455d005b0043004500450045004500490049004900490054484e004f004f004f004f004f4500005c005500550055005545590054485900")


def _bytes(text):
    demand(type(text) is str,'Global locality index text must be a string')
    try:raw=text.encode('latin1')
    except UnicodeEncodeError:demand(False,'Global locality index text outside Latin-1')
    demand(b'\0' not in raw,'Global locality index text contains NUL')
    return raw


def default_locality_weights(text):
    out=bytearray()
    for byte in _bytes(text):
        first,second=DEFAULT_WEIGHTS[2*byte:2*byte+2]
        if first:
            out.append(first)
            if second:out.append(second)
    return bytes(out)


def default_locality_anchor_key(text):
    return (default_locality_weights(text)+bytes(8))[:8]


def encode_global_localities_indexed(records,group,*,profile_word):
    """Generate default weight/raw-tie order, keys and all frame storage.

    Duplicate text retains input order. Stable identifiers rebase parents after
    sorting. Profile meaning, nondefault engines, cross-table metadata and
    complete image/search admission remain explicit surrounding dependencies.
    """
    demand(type(records) in (tuple,list) and all(type(r) is GlobalLocality for r in records),'Ordered global locality record array required')
    ordered=sorted(records,key=lambda r:(default_locality_weights(r.text),_bytes(r.text)))
    keys=[default_locality_anchor_key(ordered[i].text) for i in range(0,len(ordered),16)]
    return encode_global_localities(ordered,group,profile_word=profile_word,anchor_keys=keys)
