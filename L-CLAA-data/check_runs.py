"""Independent CSV checks for the full-size verification and encoding experiments.
Uses standard-library Python 3.9+. No code in this file changes the recorded runs.
"""
from pathlib import Path
from collections import Counter
from itertools import product
from decimal import Decimal as D
import csv, hashlib, re

SIZES=(1,20,40,60,80,100)
GROUPS=range(1,4)
SETS=range(1,11)
ORDERS=("S-A","A-S")
PATTERN=(0,1,5,2,4,3)

def check(condition,what):
    if not condition:
        raise ValueError(what)

def filehash(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def checkhashes(base,manifest):
    rows=Path(manifest).read_text(encoding="utf-8").strip().splitlines()
    seen=set()
    for row in rows:
        h,f=row.split("  ",1)
        check(f not in seen and '..' not in Path(f).parts and not Path(f).is_absolute(),f)
        check(filehash(Path(base)/f)==h,f+" digest mismatch")
        seen.add(f)
    check(bool(seen),"empty list")
    return len(seen)

def readrows(p):
    with Path(p).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))

def validate(data,groups=GROUPS):
    """Read one or more complete launches and reconstruct every assigned slot."""
    allrows={k:[] for k in ("setup","single","keys","sets","pairs","wire")}
    total=0
    for group in groups:
        root=Path(data)/("group-%d"%group)
        def load(name,n):
            rows=readrows(root/(name+".csv"))
            check(len(rows)==n, (name,len(rows)))
            for row in rows:
                check(int(row['group'])==group and row.get('valid','1')=='1',(name,group))
                for field,v in row.items():
                    if field.endswith("_ms"):
                        check(D(v).is_finite() and D(v)>=0,(name,field))
                    if field.endswith("_sha256"):
                        check(re.fullmatch(r"[a-f0-9]{64}",v),(field,group))
            allrows[name].extend(rows)
            return rows
        s=load("setup",1)[0]
        check(s["profile"]=="full","only full measurements")
        for name,value in zip(("n","m","q","k","s_key","s_sign","g","round_sd","norm_scale","window_s"),
                              (512,25600,2**25,512,2048,2**48,5,D("2.5"),D("1.25"),5)):
            check(D(s[name])==value,("profile",name))
        keys=load("keys",100)
        check([int(r["car"]) for r in keys]==list(range(1,101)),"vehicle IDs")
        single=load("single",1000)
        check([(int(x["car"]),int(x["set"])) for x in single]==list(product(range(1,101),SETS)),"single signature keys")
        check(all(int(x["bytes"])==64 and 1<=int(x["trials"])<=4096 for x in single),"payload or trials")
        sets=load("sets",10)
        check([(int(x["set"]),int(x["count"])) for x in sets]==[(i,100) for i in SETS],"sets")
        pairs=load("pairs",720)
        seen={}
        for index,row in enumerate(pairs):
            turn,within=divmod(index,60)
            block,pos=divmod(within,6)
            half,rot=divmod(turn,6)
            seq=(block+3*rot+3*(group-1))%10
            first=(rot*17+seq*7+(group-1)*31)%100
            size=SIZES[(PATTERN[pos]+rot+seq+group-1)%6]
            order=ORDERS[(seq+pos+half+group-1)%2]
            actual=tuple(int(row[f]) for f in ("set","round","block_position","position","count","first_car"))
            check(actual==(seq+1,turn+1,block+1,pos+1,size,first+1) and order==row["order"],("schedule",index))
            check(abs(D(row["total_ms"])-D(row["aggregate_ms"])-D(row["batch_verify_ms"]))<=D('0.000000002'),"time sum")
            check(D(row["total_ms"])>0 and D(row["sequential_ms"])>0,"empty measurement")
            key=(seq,size,pos)
            conditions=(block,first,rot)
            if half==0:
                check(key not in seen,key)
                seen[key]=(conditions,order)
            else:
                prior,old=seen.pop(key)
                check(prior==conditions and old!=order,("pair",key))
        check(not seen,"incomplete counterbalance")
        for i,n in product(SETS,SIZES):
            sample=[x for x in pairs if (int(x["set"]),int(x["count"]))==(i,n)]
            check(Counter((int(x["position"]),x["order"]) for x in sample)==Counter(product(range(1,7),ORDERS)),"order x position")
            check(Counter(x["order"] for x in sample[:6])==Counter({"S-A":3,"A-S":3}),"half balance")
        wire=load("wire",40)
        node=int(s["n"]); m=int(s["m"])
        common=12+8*m
        part=64+4+4+64+4*node
        matrix=4*node*node
        for index,row in enumerate(wire):
            seq,within=divmod(index,4)
            turn,pos=divmod(within,2)
            one=(group-1+seq+turn+pos)%2
            check((int(row["set"]),int(row["round"]),int(row["position"]),row["format"])==
                  (seq+1,turn+1,pos+1,("XU","X")[one]),("wire order",index))
            check(row["identical_fields"]=='1' and int(row["count"])==100,"wire validation")
            check(int(row["individual_bytes"])==100*(common+part+2*matrix),"XU single reference")
            check(int(row["bundle_bytes"])==common+100*(part+(2-one)*matrix),"packet length")
        total+=1
    for tab,key in (("setup","public_matrix_sha256"),("setup","public_keys_sha256"),("sets","public_commitments_sha256")):
        values=[x[key] for x in allrows[tab]]
        check(len(set(values))==len(values)>0,("repeat",key))
    return allrows

if __name__=="__main__":
    import sys
    data=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/"experiment/runs/primary"
    for table,rows in validate(data).items():
        print(f"{table} {len(rows)}")
    print("PASS  observed schedules, validity flags, parameter profiles, digests and byte counts")
