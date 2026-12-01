"""Canonical locality code fields and four-byte inverse; meaning remains unassigned."""
from dataclasses import dataclass
import re

TEXT=re.compile(rb'([+-])([0-9A-F])([0-9]{2})([+\-NP])([0-9]{5})\Z')
SEPARATORS={ord('N'):2,ord('P'):1,ord('+'):3,ord('-'):4}
MODELS=('packed','reverse_sign','zero_tag','swap_N_P','swap_plus_minus','little_endian_number',
        'first_number_plus_one','second_number_plus_one')


@dataclass(frozen=True)
class PackedCode:
    positive: bool
    tag: int
    first: int
    separator: int
    second: int

    def encode(self,model='packed'):
        if model not in MODELS:raise ValueError('Undeclared packed-tail model')
        if not (0<=self.tag<=15 and 0<=self.first<=99 and 0<=self.second<=65535 and self.separator in SEPARATORS):
            raise ValueError('Unsupported packed locality code')
        first=self.first+(model=='first_number_plus_one');second=self.second+(model=='second_number_plus_one')
        if first>255 or second>65535:return None
        positive=not self.positive if model=='reverse_sign' else self.positive
        tag=0 if model=='zero_tag' else self.tag
        separator=SEPARATORS[self.separator]
        if model=='swap_N_P' and separator in (1,2):separator=3-separator
        if model=='swap_plus_minus' and separator in (3,4):separator=7-separator
        return bytes([first,(tag<<4)|(8 if positive else 0)|separator])+second.to_bytes(2,'little' if model=='little_endian_number' else 'big')

    @classmethod
    def parse(cls,raw):
        match=TEXT.fullmatch(raw)
        if not match:return None
        sign,tag,first,separator,second=match.groups()
        result=cls(sign==b'+',int(tag,16),int(first),separator[0],int(second))
        if result.second>65535:return None
        return result


def coded_records(records):
    return [(r,code) for r in records if r['record_class']==4 and (code:=PackedCode.parse(bytes.fromhex(r['text_bytes']))) is not None]


def analyze_tail(b,stats):
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (64,68,72)]
    if len(b)<76 or count!=stats['tail_rows'] or size!=4*count or at<76 or at%4 or at+size!=len(b):raise ValueError('Packed tail region')
    records=coded_records(stats['decoded_records']);rows=[]
    for i in range(count):
        raw=b[at+4*i:at+4*i+4]
        matches={model:[r['index'] for r,code in records if code.encode(model)==raw] for model in MODELS}
        rows.append(dict(row_index=i,section_offset=at+4*i,raw_hex=raw.hex(),matches=matches))
    selected=all(len(r['matches']['packed'])==1 for r in rows)
    return dict(tail_rows=count,tail_offset=at,tail_size=size,rows=rows,selected_rule_passed=selected,nonempty=count>0,
                coded_records=[dict(record_index=r['index'],record_class=r['record_class'],text_bytes=r['text_bytes'],stream_offset=r['stream_offset'],
                                    positive=code.positive,tag=code.tag,first=code.first,separator=code.separator,second=code.second,encoded_hex=code.encode().hex()) for r,code in records],
                model_covered_rows={model:sum(bool(r['matches'][model]) for r in rows) for model in MODELS},
                model_unique_rows={model:sum(len(r['matches'][model])==1 for r in rows) for model in MODELS},
                unused_code_record_indices=[r['index'] for r,code in records if not any(r['index'] in row['matches']['packed'] for row in rows)])


def integrate_tail(payload,known,stats,Part):
    result=analyze_tail(b' '*20+payload,stats)
    if not result['selected_rule_passed']:raise ValueError('Unsupported packed locality tail/code relationship')
    records={r['index']:code for r,code in coded_records(stats['decoded_records'])}
    for row in result['rows']:
        code=records[row['matches']['packed'][0]]
        known.append(Part(row['section_offset']-20,'structured locality tail code','packed_locality_tail',code))
    return known,result
