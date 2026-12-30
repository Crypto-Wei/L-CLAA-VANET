"""Independently read the public LCX1 example, reconstruct U and verify LCA1."""
from pathlib import Path
import struct
import verify_public as v

def main():
    folder=Path(__file__).resolve().parents[1]/"data"/"example"
    n=v.n=8
    v.m=192
    v.q=4096
    v.A=struct.unpack("<1536I",(folder/"A.bin").read_bytes())
    raw=(folder/"batch-x.bin").read_bytes()
    original=(folder/"batch.bin").read_bytes()
    magic,dim,count=struct.unpack_from("<4sII",raw)
    v.require((magic,dim,count)==(b"LCX1",8,3),"LCX1 header")
    dst=bytearray(b"LCA1"+raw[4:12])
    k=12
    for _ in range(count):
        pid=raw[k:k+64]
        k+=64
        x=raw[k:k+4*n*n]
        k+=4*n*n
        u=v.expand(v.digest(2,pid,x),n*n)
        dst.extend(pid+x+struct.pack(f"<{n*n}I",*u))
        ts,length=struct.unpack_from("<II",raw,k)
        stop=k+8+length+4*n
        v.require(0<length<=4096 and stop<=len(raw),"length")
        dst.extend(raw[k:stop])
        k=stop
    v.require(len(raw)-k==8*v.m,"response length")
    dst.extend(raw[k:])
    v.require(bytes(dst)==original,"LCA1 comparison")
    v.parse(bytes(dst))
    v.require(len(original)-len(raw)==count*4*n*n,"byte difference")
    print(f"PASS  公開樣本3筆，X格式{len(raw):,}位元組，還原後與XU格式的{len(original):,}位元組完全相同。聚合驗章通過。")

if __name__=="__main__":
    main()
