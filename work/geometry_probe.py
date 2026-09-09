import mmap, struct, collections
f=open('ntg1.iso','rb'); image=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
members={}
for base in [2066765824,930988032,409600]:
    count=struct.unpack_from('<I',image,base+12)[0]
    for i in range(count):
        offset,size,name,word=struct.unpack_from('<II24sI',image,base+544+i*36)
        members[name.split(b'\0')[0].decode()]=(base+offset,size)
def get(name):
    off,size=members[name];return image[off:off+size]
def sections(name):
    b=get(name);p=0
    while p+20<=len(b):
        n=struct.unpack_from('>I',b,p+16)[0]
        if n<4 or p+20+n>len(b):break
        yield p,b[p:p+16].decode('ascii',errors='replace').strip(),b[p+20:p+20+n]
        p+=20+n
def dump(b):
    for p in range(0,len(b),16):print('%04x'%p,b[p:p+16].hex(' '),' '.join('%d'%x for x in struct.unpack('>'+'H'*(len(b[p:p+16])//2),b[p:p+16])))
def nodes(b):
    p=56;out=[];groups=[]
    while p+20<=len(b):
        flag,nxt=struct.unpack_from('>HH',b,p)
        if flag&0xc000!=0xc000:raise ValueError(('group',p,hex(flag)))
        count=flag&0x3fff;bound=struct.unpack_from('>4i',b,p+4);p+=20
        limit=nxt-20 if nxt else len(b)
        q=limit-2
        if nxt==0 and struct.unpack_from('>H',b,q)[0]==0:q-=2
        rev=[]
        for _ in range(count):
            idx=struct.unpack_from('>H',b,q)[0];start=idx*2-20
            if not (p<=start<=q-4):raise ValueError(('backlink',q,idx,start,p))
            rev.append((idx,start,q,b[start:q],bound));q=start-2
        if q+2!=p:raise ValueError(('group start',q+2,p))
        out.extend(reversed(rev));p=limit
        groups.append((count,nxt))
        if nxt==0:
            if p not in (len(b),len(b)-2):raise ValueError(('tail',p,len(b)))
            break
        if p!=nxt-20:raise ValueError(('group end',p,nxt-20))
    if len(out)!=struct.unpack_from('>H',b,30)[0]:raise ValueError(('nodecount',len(out),struct.unpack_from('>H',b,30)[0]))
    return out
def geometry(name):
    points=[];edges=[];stats=collections.Counter()
    for off,label,b in sections(name):
        if label!='VEKTORBLOCK':continue
        try:ns=nodes(b)
        except ValueError:stats['rejected_blocks']+=1;continue
        stats['blocks']+=1;stats['header_links']+=struct.unpack_from('>H',b,28)[0]
        ox,oy=struct.unpack_from('>2i',b,20);lookup={};records={n[0]:n for n in ns}
        for idx,p,q,r,box in ns:
            a,c=struct.unpack_from('>HH',r)
            if a<0x8000:x,y=ox+a-16384,oy+c-32768
            else:
                if len(r)<6:stats['rejected_nodes']+=1;continue
                dx,dy=struct.unpack_from('>HH',r,2)
                def unwrap(origin,raw,lo,hi):
                    import math
                    k=math.ceil((lo-origin-raw)/65536)
                    result=origin+raw+k*65536
                    return result if result<=hi and result+65536>hi else None
                x=unwrap(ox,dx,box[0],box[2]);y=unwrap(oy,dy,box[1],box[3])
            if x is None or y is None or not(box[0]<=x<=box[2] and box[1]<=y<=box[3]):stats['rejected_nodes']+=1;continue
            lookup[idx]=len(points);points.append((x,y));stats['nodes']+=1
        for idx,p,q,r,box in ns:
            if idx not in lookup:continue
            skip=6 if r[0]&128 else 4
            for at in range(p+skip,q,2):
                w=struct.unpack_from('>H',b,at)[0];target=w&0x3fff
                if w&0xc000!=0xc000 or target not in lookup:continue
                ti,tp,tq,tr,tbox=records[target];tskip=6 if tr[0]&128 else 4
                reverse=0x4000|((at+20)//2)
                if any(struct.unpack_from('>H',b,t)[0]==reverse for t in range(tp+tskip,tq,2)):
                    edges.append((lookup[idx],lookup[target]));stats['links']+=1
    return points,edges,dict(stats)
if __name__=='__main__':
    for name in ['ED722_GR0V_2.xac','ED722_GR0W_1.xac']:
        print(name)
        for p,label,b in sections(name):
            if label in ['XAC HEADER','VEKTORBLOCK']:
                print(hex(p),label,len(b));dump(b[:min(len(b),384)])
