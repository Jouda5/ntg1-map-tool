"""Read-only exploratory payload parser; excludes map-marked unreadable sections."""
import struct, collections
import geometry_probe as g

bad=[]
for line in open('ntg1.map'):
    p=line.split()
    if len(p)==3 and p[2] in '-?*/': bad.append((int(p[0],0),int(p[0],0)+int(p[1],0)))

def fields(name):
    base,_=g.members[name]
    for off,label,b in g.sections(name):
        if label!='VEKTORBLOCK' or any(lo<base+off+20+len(b) and hi>base+off for lo,hi in bad):continue
        out={}
        for idx,p,q,r,box in g.nodes(b):
            w=struct.unpack('>'+'H'*(len(r)//2),r);i=2
            if w[0]&0x8000:
                k=(w[0]>>8)&15;i=3+(1+w[3] if k==15 else k+((w[0]>>12)&1)+((w[0]>>13)&1))
            while i<len(w) and w[i]:
                v=w[i];at=idx+i;i+=1
                if v&0xc000==0xc000:
                    start=i
                    while w[i]&0x8000:i+=1
                    i+=1;out[at]=w[start:i]
                elif v&0xc000==0x8000:i+=1
                else:assert v&0xc000==0x4000
        yield off,out

attrs=struct.unpack('>2048I',next(b for _,n,b in g.sections('ED722.xah') if n=='ATTRIBUTE')[8:])
if __name__=='__main__':
    profiles=collections.defaultdict(collections.Counter);examples={}
    for name in ['ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_CZ00_1.xac','ED722_UK00_1.xac']:
        for off,fs in fields(name):
            for at,p in fs.items():
                if p[0]&0x800:continue
                if p[0]&0x7000:continue
                a=attrs[p[0]&0x7ff];key=hex(a>>16),bool(a&0x8000)
                profiles[key][len(p)]+=1;examples.setdefault(key,[])
                if len(examples[key])<3:examples[key].append((hex(a),[hex(w) for w in p]))
    for k,v in sorted(profiles.items()):print(k,dict(v),examples[k])
