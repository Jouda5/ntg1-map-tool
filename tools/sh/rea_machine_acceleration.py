"""Opt-in indexes around the unchanged SH instruction implementation.

Prepare executable ranges before enabling. Mapping topology must change only
through Memory.map/map_overlay; mutable mapped contents remain live. No opcode,
value, callee return, register or branch result is cached or replaced.
"""
from bisect import bisect_right


class Index:
    def __init__(self,rows):
        self.rows=sorted(rows,key=lambda row:row[0]);self.starts=[a for a,_ in self.rows]

    def add(self,row):
        at=bisect_right(self.starts,row[0]);self.starts.insert(at,row[0]);self.rows.insert(at,row)

    def containing(self,address,size):
        at=bisect_right(self.starts,address)-1
        if at>=0:
            start,data=self.rows[at]
            if start<=address and address+size<=start+len(data):return start,data
        return None

    def overlapping(self,address,size):
        at=bisect_right(self.starts,address)-1
        if at>=0 and address<self.rows[at][0]+len(self.rows[at][1]):return True
        at+=1
        return at<len(self.rows) and self.rows[at][0]<address+size


def accelerate(machine):
    if getattr(machine,'rea_accelerated',False):raise ValueError('Machine already accelerated')
    memory=machine.memory
    original_read,original_write=memory.read,memory.write
    original_map,original_overlay=memory.map,memory.map_overlay
    ram,overlays=Index(memory.regions),Index(memory.overlays)

    def read(address,size):
        if size not in (1,2,4):return original_read(address,size)
        if size in (2,4) and address%size:raise ValueError('Unaligned memory read')
        found=overlays.containing(address,size)
        if found is None and overlays.overlapping(address,size):raise ValueError('Read crosses runtime overlay boundary')
        if found is None and memory.base<=address and address+size<=memory.base+len(memory.image):
            return int.from_bytes(memory.image[address-memory.base:address-memory.base+size],'big')
        if found is None:found=ram.containing(address,size)
        if found is None:raise ValueError('Unmapped read: %#x/%d'%(address,size))
        start,data=found
        return int.from_bytes(data[address-start:address-start+size],'big')

    def write(address,size,value):
        if size not in (1,2,4):return original_write(address,size,value)
        if size in (2,4) and address%size:raise ValueError('Unaligned memory write')
        found=overlays.containing(address,size) or ram.containing(address,size)
        if found is None:raise ValueError('Unmapped/ROM write: %#x/%d'%(address,size))
        start,data=found
        data[address-start:address-start+size]=(value&((1<<(size*8))-1)).to_bytes(size,'big')

    def map_region(address,size):
        original_map(address,size);ram.add(memory.regions[-1])

    def map_overlay(address,size):
        original_overlay(address,size);overlays.add(memory.overlays[-1])

    memory.read,memory.write=read,write
    memory.map,memory.map_overlay=map_region,map_overlay
    declared=tuple(machine.ranges);machine.ranges=declared
    spans=[]
    for start,end in sorted(declared):
        if spans and start<=spans[-1][1]:spans[-1]=(spans[-1][0],max(end,spans[-1][1]))
        else:spans.append((start,end))
    starts=[a for a,_ in spans];allowed={};depth=0
    original_instruction=machine.instruction

    def instruction(pc,slot=False):
        nonlocal depth
        if depth==0 and machine.ranges is not declared:raise ValueError('Frozen executable ranges changed after acceleration')
        if pc not in allowed:
            at=bisect_right(starts,pc)-1
            allowed[pc]=(spans[at],) if at>=0 and spans[at][0]<=pc<spans[at][1] else ()
        prior=machine.ranges;selected=allowed[pc];machine.ranges=selected;depth+=1
        try:
            result=original_instruction(pc,slot)
            if machine.ranges is not selected:raise ValueError('Executable ranges changed during accelerated execution')
            return result
        finally:
            machine.ranges=prior;depth-=1

    machine.instruction=instruction;machine.rea_accelerated=True
    return machine
