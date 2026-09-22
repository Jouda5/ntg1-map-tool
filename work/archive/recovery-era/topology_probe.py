from geometry_probe import *
import sys

def analyze(name, verbose=True):
    blocks=[(off,b) for off,label,b in sections(name) if label=='VEKTORBLOCK']
    words={};records={};declared={}
    for bi,(off,b) in enumerate(blocks):
        declared[bi]=struct.unpack_from('>H',b,28)[0]
        for idx,p,q,r,box in nodes(b):
            ws=list(struct.unpack('>'+'H'*(len(r)//2),r));records[bi,idx]=ws
            for wi in range(3 if ws[0]&32768 else 2,len(ws)):
                words[bi,idx+wi]=((bi,idx),wi,ws[wi])
    candidates=collections.defaultdict(set);reverse=collections.defaultdict(list)
    for (bi,at),(owner,wi,w) in words.items():
        tag=w&0xc000;other=bi
        if tag==0x8000:
            if wi+1>=len(records[owner]):continue
            other=records[owner][wi+1]
            if other>=len(blocks) or other==bi:continue
        elif tag!=0x4000:continue
        forward=(other,w&0x3fff)
        if forward not in words or words[forward][2] != 0xc000|owner[1]:continue
        candidates[forward].add(owner);reverse[forward].append((bi,at))
    accepted={a:next(iter(owners)) for a,owners in candidates.items() if len(owners)==1}
    counts=collections.Counter(a[0] for a in accepted)
    if verbose:
        print(name, 'declared',sum(declared.values()),'matched',len(accepted))
        print('block discrepancies',[(b,declared[b],counts[b]) for b in declared if declared[b]!=counts[b]])
        for a,owners in candidates.items():
            if len(owners)>1 or words[a][0] in owners:
                print('ambiguous/self',a,'forward',words[a],'owners',owners,'reverse',reverse[a])
                for o in owners|{words[a][0]}:print(o,' '.join('%04x'%w for w in records[o]))
    return blocks,words,records,candidates,reverse,accepted,declared

def framed(records, supported=None):
    starts={};payloads={}
    for owner,ws in records.items():
        i=3 if ws[0]&32768 else 2
        if supported is not None:
            while i<len(ws) and (owner[0],owner[1]+i) not in supported:i+=1
        while i<len(ws):
            w=ws[i];tag=w&0xc000
            if w==0:break
            address=(owner[0],owner[1]+i)
            if tag==0xc000:
                starts[address]='f';i+=1;start=i
                while i<len(ws):
                    v=ws[i];i+=1
                    if v<32768:break
                payloads[address]=ws[start:i]
            elif tag==0x4000:starts[address]='r';i+=1
            elif tag==0x8000:starts[address]='r';i+=2
            else:break
    return starts,payloads

if __name__=='__main__':
    for name in sys.argv[1:]:analyze(name)
