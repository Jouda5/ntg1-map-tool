"""Compact reading aids for the raw big-endian SuperH firmware images.

    SH_IMAGE=path python3 tools/sh/shdis.py dis 0c3fea74:200 [ADDR:COUNT ...]
    SH_IMAGE=path python3 tools/sh/shdis.py funcs 0c3f4f90 0c3f6c00

dis prints a disassembly with PC-relative literal-pool values resolved
(and C strings shown), and annotates jsr with the call target loaded
earlier in the function. funcs lists prologue-detected functions in a
range with their call targets, referenced strings and constants. Optional
tools/sh/names.json ({"0c3ef53c": "rd_u16", ...}) labels addresses.
Defaults: SH_IMAGE = the V19 application image under outputs/, SH_BASE =
0x0c002000. It is a heuristic reader (data can decode as code); use REA/Rizin
for anything authoritative.
"""
import json
import os
import struct
import sys

IMG = os.environ.get("SH_IMAGE", "outputs/software-unpack-v117/B00306710.XBD.decoded.bin")
BASE = int(os.environ.get("SH_BASE", "0x0c002000"), 16)
img = open(IMG, "rb").read()
def w16(a): return struct.unpack('>H',img[a-BASE:a-BASE+2])[0]
def w32(a): return struct.unpack('>I',img[a-BASE:a-BASE+4])[0]
def cstr(a):
    if not (BASE<=a<BASE+len(img)): return None
    s=a-BASE; e=img.find(b'\0',s)
    t=img[s:e]
    if 3<=len(t)<120 and all(32<=c<127 or c>=0xa0 for c in t): return t.decode('latin1')
    return None
def func_starts(lo,hi):
    out=[]
    a=lo
    while a<hi:
        if w16(a)==0x4f22:  # sts.l pr,@-r15
            s=a
            while (w16(s-2)&0xff0f)==0x2f06: s-=2
            out.append(s)
        a+=2
    return out
def pool_loads(lo,hi):
    """yield (pc, reg, value, kind) for mov.l/mov.w pc-relative in [lo,hi)"""
    a=lo
    while a<hi:
        op=w16(a)
        if op>>12==0xD:
            t=(a&~3)+4+(op&0xff)*4; yield a,(op>>8)&15,w32(t),'l'
        elif op>>12==0x9:
            t=a+4+(op&0xff)*2; v=w16(t); v= v-0x10000 if v&0x8000 else v; yield a,(op>>8)&15,v,'w'
        a+=2
def calls(lo,hi):
    regs={}
    out=[]
    a=lo
    while a<hi:
        op=w16(a)
        if op>>12==0xD:
            t=(a&~3)+4+(op&0xff)*4; regs[(op>>8)&15]=w32(t)
        if (op&0xf0ff)==0x400b:  # jsr @rn
            r=(op>>8)&15; out.append((a,regs.get(r)))
        if (op&0xf000)==0xb000:  # bsr
            d=op&0xfff; d=d-0x1000 if d&0x800 else d; out.append((a,a+4+2*d))
        a+=2
    return out

NAMES = {}
def d(a):
    op=w16(a); n=(op>>8)&15; m=(op>>4)&15; i8=op&0xff; s8=i8-256 if i8&0x80 else i8
    hi=op>>12; lo4=op&15; c=''
    def disp12():
        x=op&0xfff; x=x-0x1000 if x&0x800 else x; return a+4+2*x
    if hi==0xD:
        t=(a&~3)+4+i8*4; v=w32(t); s=cstr(v)
        c=f'  ; ={v:#x}'+(f' "{s[:50]}"' if s else '')+(f' <{NAMES[v]}>' if v in NAMES else '')
        return f'mov.l @({t:#x}),r{n}'+c
    if hi==0x9:
        t=a+4+i8*2; v=w16(t); v=v-0x10000 if v&0x8000 else v
        return f'mov.w @({t:#x}),r{n}  ; ={v:#x}'
    if hi==0xE: return f'mov #{s8},r{n}'
    if hi==0x7: return f'add #{s8},r{n}'
    if hi==0xA: return f'bra {disp12():#x}'
    if hi==0xB: t=disp12(); return f'bsr {t:#x}'+(f' <{NAMES[t]}>' if t in NAMES else '')
    if hi==0x5: return f'mov.l @({lo4*4:#x},r{m}),r{n}'
    if hi==0x1: return f'mov.l r{m},@({lo4*4:#x},r{n})'
    if hi==0x8:
        sub=n
        tb={0x0:'mov.b r0,@(%#x,r%d)'%(lo4,m),0x1:'mov.w r0,@(%#x,r%d)'%(lo4*2,m),
            0x4:'mov.b @(%#x,r%d),r0'%(lo4,m),0x5:'mov.w @(%#x,r%d),r0'%(lo4*2,m),
            0x8:f'cmp/eq #{s8},r0',0x9:f'bt {a+4+2*s8:#x}',0xB:f'bf {a+4+2*s8:#x}',
            0xD:f'bt/s {a+4+2*s8:#x}',0xF:f'bf/s {a+4+2*s8:#x}'}
        return tb.get(sub,f'.word {op:#06x}')
    if hi==0xC:
        tb={0x0:f'mov.b r0,@({i8:#x},gbr)',0x1:f'mov.w r0,@({i8*2:#x},gbr)',0x2:f'mov.l r0,@({i8*4:#x},gbr)',
            0x4:f'mov.b @({i8:#x},gbr),r0',0x5:f'mov.w @({i8*2:#x},gbr),r0',0x6:f'mov.l @({i8*4:#x},gbr),r0',
            0x7:f'mova @({(a&~3)+4+i8*4:#x}),r0',0x8:f'tst #{i8:#x},r0',0x9:f'and #{i8:#x},r0',0xA:f'xor #{i8:#x},r0',0xB:f'or #{i8:#x},r0',0x3:f'trapa #{i8}'}
        return tb.get(n,f'.word {op:#06x}')
    if hi==0x6:
        tb=['mov.b @r{m},r{n}','mov.w @r{m},r{n}','mov.l @r{m},r{n}','mov r{m},r{n}','mov.b @r{m}+,r{n}','mov.w @r{m}+,r{n}','mov.l @r{m}+,r{n}','not r{m},r{n}',
            'swap.b r{m},r{n}','swap.w r{m},r{n}','negc r{m},r{n}','neg r{m},r{n}','extu.b r{m},r{n}','extu.w r{m},r{n}','exts.b r{m},r{n}','exts.w r{m},r{n}']
        return tb[lo4].format(m=m,n=n)
    if hi==0x2:
        tb={0:'mov.b r{m},@r{n}',1:'mov.w r{m},@r{n}',2:'mov.l r{m},@r{n}',4:'mov.b r{m},@-r{n}',5:'mov.w r{m},@-r{n}',6:'mov.l r{m},@-r{n}',
            7:'div0s r{m},r{n}',8:'tst r{m},r{n}',9:'and r{m},r{n}',0xA:'xor r{m},r{n}',0xB:'or r{m},r{n}',0xC:'cmp/str r{m},r{n}',0xD:'xtrct r{m},r{n}',0xE:'mulu.w r{m},r{n}',0xF:'muls.w r{m},r{n}'}
        return tb.get(lo4,'.word %#06x'%op).format(m=m,n=n)
    if hi==0x3:
        tb={0:'cmp/eq r{m},r{n}',2:'cmp/hs r{m},r{n}',3:'cmp/ge r{m},r{n}',4:'div1 r{m},r{n}',5:'dmulu.l r{m},r{n}',6:'cmp/hi r{m},r{n}',7:'cmp/gt r{m},r{n}',
            8:'sub r{m},r{n}',0xA:'subc r{m},r{n}',0xB:'subv r{m},r{n}',0xC:'add r{m},r{n}',0xD:'dmuls.l r{m},r{n}',0xE:'addc r{m},r{n}',0xF:'addv r{m},r{n}'}
        return tb.get(lo4,'.word %#06x'%op).format(m=m,n=n)
    if hi==0x0:
        tb={4:'mov.b r{m},@(r0,r{n})',5:'mov.w r{m},@(r0,r{n})',6:'mov.l r{m},@(r0,r{n})',7:'mul.l r{m},r{n}',0xC:'mov.b @(r0,r{m}),r{n}',0xD:'mov.w @(r0,r{m}),r{n}',0xE:'mov.l @(r0,r{m}),r{n}',0xF:'mac.l'}
        if lo4 in tb: return tb[lo4].format(m=m,n=n)
        x=op&0xff
        t2={0x09:'nop',0x0b:'rts',0x08:'clrt',0x18:'sett',0x19:'div0u',0x28:'clrmac',0x2b:'rte'}
        if op in t2: return t2[op]
        t3={0x0a:'sts mach,r{n}',0x1a:'sts macl,r{n}',0x29:'movt r{n}',0x02:'stc sr,r{n}',0x12:'stc gbr,r{n}',0x23:'braf r{n}',0x03:'bsrf r{n}',0x2a:'sts pr,r{n}'}
        if x in t3: return t3[x].format(n=n)
        return '.word %#06x'%op
    if hi==0x4:
        x=op&0xff
        t={0x00:'shll',0x01:'shlr',0x04:'rotl',0x05:'rotr',0x08:'shll2',0x09:'shlr2',0x18:'shll8',0x19:'shlr8',0x28:'shll16',0x29:'shlr16',
           0x20:'shal',0x21:'shar',0x24:'rotcl',0x25:'rotcr',0x10:'dt',0x11:'cmp/pz',0x15:'cmp/pl',0x0b:'jsr @',0x2b:'jmp @',0x1b:'tas.b @',0x22:'sts.l pr,@-',0x26:'lds.l @+?pr',0x1e:'ldc gbr<-',0x0e:'ldc sr<-',0x2a:'lds pr<-',0x1a:'lds macl<-',0x0a:'lds mach<-',
           0x06:'lds.l mach<-@+',0x16:'lds.l macl<-@+',0x02:'sts.l mach,@-',0x12:'sts.l macl,@-'}
        if lo4==0xC: return f'shad r{m},r{n}'
        if lo4==0xD: return f'shld r{m},r{n}'
        if lo4==0xF: return 'mac.w'
        if x==0x26: return f'lds.l @r{n}+,pr'
        if x==0x0b:
            return f'jsr @r{n}'
        if x in t: return t[x]+f'r{n}' if t[x].endswith(('@','<-','@-','@+')) else t[x]+f' r{n}'
        return '.word %#06x'%op
    if hi==0xF: return '.fpu %#06x'%op
    return '.word %#06x'%op
def dis(a,n):
    regs={}
    out=[]
    for k in range(n):
        s=d(a)
        op=w16(a)
        if op>>12==0xD:
            regs[(op>>8)&15]=w32((a&~3)+4+(op&0xff)*4)
        if (op&0xf0ff)==0x400b:
            v=regs.get((op>>8)&15)
            if v is not None: s+=f'  -> {v:#x}'+(f' <{NAMES[v]}>' if v in NAMES else '')
        out.append(f'{a:08x}  {s}')
        a+=2
    return '\n'.join(out)


def main(argv):
    nf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "names.json")
    if os.path.exists(nf):
        NAMES.update({int(k, 16): v for k, v in json.load(open(nf)).items()})
    if not argv or argv[0] not in ("dis", "funcs"):
        print(__doc__)
        return 2
    if argv[0] == "dis":
        for spec in argv[1:]:
            a, n = spec.split(":")
            print(f"--- {a}")
            print(dis(int(a, 16), int(n)))
    else:
        lo, hi = int(argv[1], 16), int(argv[2], 16)
        fs = func_starts(lo, hi) + [hi]
        for s, e in zip(fs, fs[1:]):
            strs, consts = [], []
            for pc, r, v, k in pool_loads(s, e):
                st = cstr(v) if k == "l" else None
                if st:
                    strs.append(st[:60])
                elif k == "l" and not (BASE <= v < BASE + len(img)):
                    consts.append(hex(v))
            cs = [hex(t) if t else "?" for _, t in calls(s, e)]
            print(f"{s:08x}-{e:08x} calls={','.join(cs[:14])} strs={strs[:4]} consts={consts[:6]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
