"""Semantic version-5 numeric groups; no section-header or image admission.

The original reader verifies these numeric encodings separately from the frozen
historical HouseNumberDecoder. References must still be validated against a map.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class NumberRange:
    first: int
    last: int
    step: int = 1

    def __post_init__(self):
        if any(type(v) is not int for v in (self.first,self.last,self.step)):
            raise ValueError('Integer numeric endpoints and step required')
        if not 1 <= self.first <= 0x7fffffff or not 1 <= self.last <= 0x7fffffff:
            raise ValueError('Positive signed-32-bit house numbers required')
        if self.step not in (1,2) or (self.last-self.first)%self.step:
            raise ValueError('Inclusive range must preserve its declared step')


def _wide(value):
    """First byte has eight data bits; following bytes have seven each, minimum two."""
    n=2
    while value >= 1 << (8+7*(n-1)):n+=1
    return bytes([value >> (7*(n-1))]+[
        ((value >> (7*i))&127) | (128 if i else 0) for i in range(n-2,-1,-1)])


def encode_side(side):
    """Return (nibble, payload) for a semantic numeric side, or absence."""
    if side is None:return 0,b''
    if not isinstance(side,NumberRange):raise ValueError('NumberRange or None required')
    first,last,step=side.first,side.last,side.step
    if first==last:return (1,bytes([first])) if first<=255 else (5,_wide(first))
    parity=step-1;delta=(last-first)//step
    if max(first,last)<=255:return 2+parity,bytes([first,last])
    if first<=1023 and -32<=delta<=31:
        return 8+parity,bytes([((delta+32)<<2)|(first>>8),first&255])
    if first<=65535 and -128<=delta<=127:
        return 10+parity,first.to_bytes(2,'big')+bytes([delta+128])
    if max(first,last)<=65535:return 6+parity,first.to_bytes(2,'big')+last.to_bytes(2,'big')
    if min(first,last)>=65536:return 14+parity,_wide(first-65536)+_wide(last-65536)
    raise ValueError('Unsupported range crossing the 65536 extended-endpoint boundary')


def encode_group(left,right,references,*,derive_right=False):
    """Encode one group with independently absolute (block, word-index) references.

This emits no header count, street index, locality, or postcode data. It does
not validate road existence, street ownership, topology or physical side.
"""
    low,a=encode_side(left);high,b=encode_side(right)
    if not low and not high:raise ValueError('A group must contain a numeric side')
    if derive_right:
        if left is None or right is None or left.step!=right.step or right.first==right.last:
            raise ValueError('Derived right range requires two ranges with matching steps')
        start,end=right.first-left.first,right.last-left.last
        if not -8<=start<=7 or not -8<=end<=7:raise ValueError('Derived offsets outside signed nibble domain')
        high=12+(right.step-1);b=bytes([((start+8)<<4)|(end+8)])
    refs=list(references)
    if not refs:raise ValueError('At least one absolute road reference required')
    chain=bytearray()
    for i,ref in enumerate(refs):
        if not isinstance(ref,(tuple,list)) or len(ref)!=2:raise ValueError('Expected block and word index')
        block,word=ref
        if type(block) is not int or type(word) is not int or not 0<=block<128 or not 0<=word<16384:
            raise ValueError('Reference outside admitted absolute short-block domain')
        chain.extend([(128 if i+1<len(refs) else 0)|64|(word>>8),word&255,block])
    return bytes([(high<<4)|low])+a+b+chain
