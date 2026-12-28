#!/usr/bin/env python3
"""Independent small-vector check. Uses only Python's standard library and public data."""
from pathlib import Path
import hashlib
import struct
import sys

def require(v, name):
    if not v:
        raise ValueError(name)

def le(v):
    return struct.pack("<I",v)

def digest(tag, *fields):
    return hashlib.sha256(bytes([tag]) + b"".join(le(len(f))+f for f in fields)).digest()

def expand(seed, count):
    stream = b"".join(hashlib.sha256(seed+le(i)).digest() for i in range((count+7)//8))
    return [x%q for x in struct.unpack_from(f"<{count}I",stream)]

def product(a,v):
    return [sum(x*y for x,y in zip(a[i*len(v):(i+1)*len(v)],v))%q for i in range(n)]

def parse(data):
    magic,dim,count = struct.unpack_from("<4sII",data)
    require(magic==b"LCA1" and dim==n and 1<=count<=100,"header")
    rest = data[12:]
    rows = []
    for _ in range(count):
        pid = rest[:64]
        xbytes = rest[64:64+4*n*n]
        x = struct.unpack(f"<{n*n}I",xbytes)
        u = struct.unpack_from(f"<{n*n}I",rest,64+4*n*n)
        require(list(u)==expand(digest(2,pid,xbytes),n*n),"H2")
        t,l = struct.unpack_from("<II",rest,64+8*n*n)
        rest = rest[72+8*n*n:]
        msg,wb = rest[:l],rest[l:l+4*n]
        w = struct.unpack(f"<{n}I",wb)
        rest = rest[l+4*n:]
        h3 = expand(digest(3,pid,wb,msg),n)
        h4 = expand(digest(4,pid,xbytes,wb,msg,le(t)),n)
        rhs = [(z+a+b)%q for z,a,b in zip(w,product(x,h3),product(u,h4))]
        rows.append((pid,x,u,t,msg,w,rhs))
    z = struct.unpack(f"<{m}q",rest)
    require(product(A,z)==[sum(r[-1][j] for r in rows)%q for j in range(n)],"verification equation")
    return rows,z

if __name__=="__main__":
    args = [a for a in sys.argv[1:] if a != "--details"]
    folder = Path(args[0]) if args else Path(__file__).resolve().parents[1]/"data"/"example"
    n,m,q = 8,192,4096
    A = struct.unpack(f"<{m*n}I",(folder/"A.bin").read_bytes())
    singles = [parse((folder/f"signed{i}.bin").read_bytes()) for i in range(3)]
    items,z = parse((folder/"batch.bin").read_bytes())
    require([x[0][0] for x in singles]==items,"retained public fields")
    require(all(sum(y*y for y in s[1]) <= m*(5*(2**26)//4)**2 for s in singles),"norm")
    require(tuple(map(sum,zip(*(s[1] for s in singles))))==z,"integer aggregate")
    print("[PASS] Python independent check | H2,H3,H4 | 3 signatures | exact sum | 1 batch")

    if "--details" in sys.argv:
        print("PID (first six bytes)          z[0]     RHS[0]")
        for rows,resp in singles:
            print(f"{rows[0][0][:6].hex():>21}  {resp[0]:12,d}   {rows[0][-1][0]:8,d}")
        print(f"{'batch':>21}  {z[0]:12,d}   {product(A,z)[0]:8,d}")
        print("A z_agg mod q =",product(A,z))
