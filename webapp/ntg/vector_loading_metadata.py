"""Derive bounded XAC/XAH vector loading fields from emitted detailed frames.

Partition membership is explicit input. This derives storage lengths, bounds,
counts and ranges; it does not select hierarchy partitions or generate the
remaining XAC metadata, entities or complete map image.
"""
from dataclasses import dataclass
from struct import pack_into, unpack_from

from .core import demand
from .xah_layers import XahLayerRow


@dataclass(frozen=True)
class VectorLoadingMetadata:
    tile_code: bytes
    runtime_base: int
    vector_count: int
    vector_offset: int
    vector_span: int
    bounds: tuple
    node_count: int
    link_count: int
    cutoffs: tuple
    subcutoffs: tuple

    @property
    def xac_fields(self):
        """Member-relative DWORD fields; unrelated header fields stay explicit."""
        result = dict(zip((84,88,92,96), self.bounds))
        result.update({100:self.node_count,104:self.link_count,108:self.runtime_base,
                       112:self.vector_count,116:self.vector_offset,120:self.vector_span})
        result.update(zip((124,128,132,136), self.cutoffs))
        result.update(zip((164,168), self.subcutoffs))
        return result

    @property
    def base_record(self):
        """XAH version-3 row with no entity sections; opaque fields are zero."""
        raw = bytearray(84)
        raw[:4] = self.tile_code
        pack_into('>4I',raw,4,*self.cutoffs)
        pack_into('>2I',raw,68,*self.subcutoffs)
        return bytes(raw)

    @property
    def layer_row(self):
        """L1 row; ZF/relationship spans are absent in this vector-only profile."""
        offset = self.vector_offset if self.vector_count else 0
        return XahLayerRow(self.vector_count,tuple(value & 0xffffffff for value in self.bounds),
                           (offset,self.vector_span,0,0,0,0))


def derive_vector_loading_metadata(tile_code, frames, *, vector_offset,
                                   cutoff_ordinals, subcutoff_ordinals):
    """Require consecutive existing IDs and a repeated base in detailed frames.

    Runtime IDs are allocated by the caller's section/layer inventory before
    frame encoding. No embedded references are rewritten here. The supplied
    cutoff ordinals describe physical partitions; all byte cutoffs are derived.
    Empty regions use the XAC absent-base sentinel and runtime base zero.
    """
    frames = tuple(frames)
    demand(type(tile_code) is bytes and len(tile_code)==4
           and all(32 <= value < 127 for value in tile_code), 'Expected four ASCII tile bytes')
    demand(type(vector_offset) is int and 196 <= vector_offset <= 0xffffffff
           and vector_offset % 4 == 0, 'Invalid member-relative vector offset')
    demand(len(frames) <= 65535, 'Vector count exceeds runtime u16')
    cutoff_ordinals, subcutoff_ordinals = tuple(cutoff_ordinals), tuple(subcutoff_ordinals)
    demand(len(cutoff_ordinals)==4 and len(subcutoff_ordinals)==2, 'Invalid partition arity')
    order = (0,subcutoff_ordinals[0],cutoff_ordinals[0],cutoff_ordinals[1],
             subcutoff_ordinals[1],cutoff_ordinals[2],cutoff_ordinals[3],len(frames))
    demand(all(type(value) is int for value in order)
           and all(a <= b for a,b in zip(order,order[1:])), 'Invalid physical partition ordinals')
    starts = [0]
    bounds, nodes, links = [], 0, 0
    base = 0
    for index, frame in enumerate(frames):
        demand(type(frame) is bytes and len(frame)>=100 and len(frame)%4==0
               and frame[:16]==b'VEKTORBLOCK     '
               and int.from_bytes(frame[16:20],'big')+20==len(frame)
               and int.from_bytes(frame[20:22],'big')==3, 'Invalid detailed vector frame')
        current, repeated = unpack_from('>HH',frame,52)
        if index==0:
            base = current
        demand(current==base+index and repeated==base, 'Nonconsecutive or inconsistent runtime vector IDs')
        box = unpack_from('>4i',frame,24)
        demand(box[0] <= box[2] and box[1] <= box[3], 'Invalid detailed vector bounds')
        bounds.append(box)
        roads, points = unpack_from('>HH',frame,48)
        nodes += points
        links += roads
        starts.append(starts[-1]+len(frame))
    demand(nodes <= 0xffffffff and links <= 0xffffffff
           and vector_offset+starts[-1] <= 0xffffffff, 'Member vector totals exceed u32')
    box = ((min(row[0] for row in bounds), min(row[1] for row in bounds),
            max(row[2] for row in bounds), max(row[3] for row in bounds))
           if bounds else (0,0,0,0))
    return VectorLoadingMetadata(tile_code,base,len(frames),vector_offset if frames else 0xffffffff,
        starts[-1],box,nodes,links,tuple(starts[i] for i in cutoff_ordinals),
        tuple(starts[i] for i in subcutoff_ordinals))
