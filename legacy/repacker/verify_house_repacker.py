"""Independent raw address/coverage audit; no writer or house reader imports."""
from collections import Counter


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit_houses(member, raw, sections, vector_audits, native=None):
    houses = [s for s in sections if s.name == 'HAUSNUMMERN']
    names = [s for s in sections if s.name == 'ZE-NAMEN']
    if not houses:
        check(member['house_numbers'] == [], 'House audit unexpected tables')
        return []
    check(len(houses) == len(names) == 1, 'House audit ambiguous sections')
    street = names[0]
    name_raw = raw[street.offset:street.offset+street.size]
    name_count = int.from_bytes(name_raw[36:40], 'big')
    # Separate raw street-association traversal, already cross-checked with Swift
    # by audit_streets; no association values are trusted from the writer report.
    at = int.from_bytes(name_raw[80:84], 'big')
    stop = at + int.from_bytes(name_raw[84:88], 'big')
    targets = set()
    while at+8 <= stop and name_raw[at:at+8] != b'\xff'*8:
        block = int.from_bytes(name_raw[at:at+2], 'big')
        length = int.from_bytes(name_raw[at+4:at+8], 'big')
        check(block < len(vector_audits) and length % 2 == 0 and at+8+length <= stop,
              'House audit association bounds')
        active = None
        for p in range(at+8, at+8+length, 2):
            word = int.from_bytes(name_raw[p:p+2], 'big')
            if word >= 32768:
                active = word-32768
                check(active < name_count, 'House audit association ID')
            else:
                check(active is not None and word in vector_audits[block][1], 'House audit association target')
                targets.add((active, block, word//2))
        at = (at+8+length+3) & ~3
    check(at+8 == stop and name_raw[at:stop] == b'\xff'*8, 'House audit association terminator')
    summaries, chains = [], []
    for s in houses:
        b = raw[s.offset:s.offset+s.size]
        def num(p, n=4):
            check(0 <= p and p+n <= len(b), 'House audit field bounds')
            return int.from_bytes(b[p:p+n], 'big')
        check(num(20, 2) == 5, 'House audit version')
        n, table, table_size, entry_count, data, length = [num(p) for p in range(24, 48, 4)]
        check(n == name_count+1 and table_size == n*3 and 48 <= table and
              table+table_size <= data and data+length <= len(b), 'House audit header regions')
        ends = [num(table+3*i, 3) for i in range(n)]
        check(ends[0] == 0 and ends[-1] == length and all(x <= y for x, y in zip(ends, ends[1:])),
              'House audit index bounds')
        expected = []
        def expect(p, n, label, status='regenerated'):
            if n:
                expected.append((p, n, label, status))
        expect(20, 2, 'house version')
        for p, label in [(24,'house derived index count'), (28,'house section-relative index offset'),
                         (32,'house derived index size'), (40,'house section-relative payload offset'),
                         (44,'house derived payload size')]:
            expect(p, 4, label)
        for i in range(n):
            expect(table+3*i, 3, 'house derived record offset')
        stats = dict(records=n-1, nonempty_records=0, groups=0, references=0,
                     absolute_references=0, short_deltas=0, long_deltas=0,
                     unresolved_records=[], unresolved_side_bytes=0, side_forms={},
                     address_entry_count=entry_count, index_bytes=table_size, record_bytes=length)
        forms = Counter()
        block = word = None
        for name_id in range(n-1):
            p, end = data+ends[name_id], data+ends[name_id+1]
            if p == end:
                continue
            stats['nonempty_records'] += 1
            if b[p:end] == b'\0\0':
                expect(p, 2, 'house unresolved zero record', 'preserved')
                stats['unresolved_records'].append(name_id)
                block = word = None
                continue
            while p < end:
                flags = b[p];expect(p, 1, 'house side flags');p += 1
                for nibble in (flags % 16, flags//16):
                    forms[str(nibble)] += 1
                    width = ([0,1,2,2,0,2,4,4,2,2,3,3,1,1,1,1])[nibble]
                    check(p+width <= end, 'House audit side truncated')
                    if nibble in (6,7,8):
                        expect(p, width, 'house unresolved side bytes', 'preserved')
                        stats['unresolved_side_bytes'] += width
                    elif nibble == 9:
                        expect(p, 1, 'house unresolved side modifier', 'preserved')
                        expect(p+1, 1, 'house side values')
                        stats['unresolved_side_bytes'] += 1
                    else:
                        expect(p, width, 'house side values')
                    p += width
                stats['groups'] += 1
                while True:
                    check(p < end, 'House audit missing chain')
                    first = b[p];mode = first & 96
                    width = 1 if mode == 0 else 2 if mode == 32 else 3
                    check(p+width <= end, 'House audit chain truncated')
                    if width == 3:
                        word, block = (first & 63)*256+b[p+1], b[p+2]
                        stats['absolute_references'] += 1
                    else:
                        check(word is not None, 'House audit relative reference without safe base')
                        word += (first % 32-16) if width == 1 else (first % 32*256+b[p+1]-4096)
                        stats['short_deltas' if width == 1 else 'long_deltas'] += 1
                    check(0 <= block < len(vector_audits) and 2*word in vector_audits[block][1],
                          'House audit forward target')
                    check((name_id,block,word) in targets, 'House audit own street association')
                    expect(p, width, 'house link reference')
                    chains.append(dict(name_id=name_id, offset=s.offset+p, block=block, word=word, width=width))
                    stats['references'] += 1;p += width
                    if first < 128:
                        break
            check(p == end, 'House audit record end')
        # Every gap must have remained opaque, including the unexplained entry
        # count, header word and alignment. Check the entire partition, not labels
        # alone, so moving/removing an opaque designation is a failing control.
        cursor = 20;complete = []
        for p, size, label, status in sorted(expected):
            check(cursor <= p, 'House audit span overlap')
            if cursor < p:
                complete.append((s.offset+cursor,p-cursor,'HAUSNUMMERN: preserved bytes','preserved'))
            complete.append((s.offset+p,size,label,status));cursor = p+size
        if cursor < len(b):
            complete.append((s.offset+cursor,len(b)-cursor,'HAUSNUMMERN: preserved bytes','preserved'))
        actual = [(p['offset'],p['size'],p['label'],p['status']) for p in member['spans']
                  if s.offset+20 <= p['offset'] < s.offset+s.size]
        check(actual == complete, 'House audit complete span map differs')
        check(not any(p.get('preserved_subspans') for p in member['spans']
                      if s.offset+20 <= p['offset'] < s.offset+s.size), 'House audit unexpected nested preservation')
        stats['side_forms'] = dict(sorted(forms.items(), key=lambda kv:int(kv[0])))
        summaries.append(dict(section_offset=s.offset, **stats))
    check(summaries == member['house_numbers'], 'House audit summary differs')
    if native is not None:
        check(native['sha256'] == member['source_sha256'] and native['references'] == chains and
              native['inverse_exact'] is True and
              native['unresolved_records'] == summaries[0]['unresolved_records'], 'Native house audit differs')
    return chains
