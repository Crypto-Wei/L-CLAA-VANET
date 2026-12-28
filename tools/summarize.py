#!/usr/bin/env python3
"""Check and summarize the measured data. Standard library only."""
from pathlib import Path
from statistics import fmean, median, stdev
import math,csv,sys
from collections import Counter

def read(path):
    with path.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))

def require(v,why):
    if not v: raise ValueError(why)

def write(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()))
        w.writeheader()
        for row in rows:
            w.writerow({k:(f"{v:.9f}" if isinstance(v,float) else v) for k,v in row.items()})

def stats(xs):
    a=list(map(float,xs))
    require(len(a)>1 and all(x>=0 and math.isfinite(x) for x in a),"invalid samples")
    return dict(samples=len(a),mean=fmean(a),median=median(a),sd=stdev(a),
                p95=sorted(a)[math.ceil(.95*len(a))-1],minimum=min(a),maximum=max(a))

def summarize(folder,out):
    cfg,keys,singles,batch,wire=[read(folder/(name+".csv")) for name in ("setup","keys","single","batch","wire")]
    require(len(cfg)==1 and len(keys)==100 and len(singles)==1000,"record counts")
    n,m=int(cfg[0]["n"]),int(cfg[0]["m"])
    require((n,m) in [(512,25600),(8,192)],"parameters")
    require(int(cfg[0]["q"])==(2**25 if n==512 else 4096),"q")
    require({int(x["car"]) for x in keys}==set(range(1,101)),"unique keys")
    require({(int(x["car"]),int(x["seq"])) for x in singles}=={(c,s) for c in range(1,101) for s in range(1,11)},"unique signatures")
    require(all(x["valid"]=="1" for x in keys+singles+batch),"invalid result")
    require(all(int(r["trials"])>=1 for r in singles),"attempt count")
    require(len(batch)==180 and len(wire)==6,"batch records")
    op=[]
    for rows,fields in [(keys,["vehicle_prep_ms","ta_issue_ms","vehicle_check_ms"]),(singles,["pid_ms","sign_ms","trials","verify_ms"])]:
        for f in fields:op.append(dict(operation=f,**stats(r[f] for r in rows)))
    group=[];cost=[];dist=[]
    for size in [1,20,40,60,80,100]:
        sets=[r for r in batch if int(r["count"])==size]
        require(len(sets)==30 and {int(r["rep"]) for r in sets}==set(range(1,31)),"pairing")
        require(Counter(r["order"] for r in sets)=={"S-A":15,"A-S":15},"order balance")
        for r in sets:
            require(int(r["first_car"])==1+17*(int(r["rep"])-1)%100,"circular sample")
            require(abs(float(r["aggregate_ms"])+float(r["batch_verify_ms"])-float(r["total_ms"]))<2e-8,"time identity")
        row={"count":size}
        for var,k in [("sequential_ms","seq"),("aggregate_ms","agg"),("batch_verify_ms","verify"),("total_ms","total")]:
            vals=stats(r[var] for r in sets)
            row.update({k+"_"+f:v for f,v in vals.items() if f in ("mean","median","sd","p95")})
        row.update(speedup=row["seq_mean"]/row["total_mean"],reduction_pct=100*(1-row["total_mean"]/row["seq_mean"]),
              paired_wins=sum(float(r["total_ms"])<float(r["sequential_ms"]) for r in sets))
        group.append(row)
        frame=next(r for r in wire if int(r["count"])==size)
        one,many=int(frame["individual_bytes"]),int(frame["bundle_bytes"])
        record=64+8*n*n+4+4+64+4*n
        require(frame["decoded_valid"]=="1" and one==size*(12+record+8*m) and many==12+size*record+8*m,"wire size")
        d=dict(count=size,single_frames=one,bundle=many,saved=one-many,saved_pct=100*(one-many)/one)
        if n==512:
            d.update(paper_individual=900824*size,paper_bundle=820824*size+80000,
                     paper_saved_pct=100*(80000*(size-1))/(900824*size))
        cost.append(d)
    for tries,num in sorted(Counter(int(r["trials"]) for r in singles).items()):
        dist.append(dict(trials=tries,frequency=num,mean_sign_ms=fmean(float(r["sign_ms"]) for r in singles if int(r["trials"])==tries)))
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [("operations",op),("batch_summary",group),("bytes",cost),("attempts",dist)]:
        write(out/(name+".csv"),rows)
    print(f"L-CLAA | n={n} m={m} | 100 keys, 1000 signatures, 180 pairs")
    print("operation               mean        median       sample SD")
    for r in op:
        print(f'{r["operation"]:<18} {r["mean"]:11.6f}   {r["median"]:11.6f}   {r["sd"]:11.6f}')
    print("batch    sequential    aggregate     verify        total   speedup")
    for r in group:
        print(f'{r["count"]:5}  {r["seq_mean"]:12.4f}  {r["agg_mean"]:11.4f}  {r["verify_mean"]:9.4f}  {r["total_mean"]:11.4f}  {r["speedup"]:7.3f}x')
    print("All times in ms. Trials are counts. Total = aggregate + verify.")
    print("[PASS] Pairing, time identities, frame sizes and validation flags.")
    return op,group,cost,dist

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    base=Path(sys.argv[1]) if len(sys.argv)>1 else root/"data"/"full"
    dest=Path(sys.argv[2]) if len(sys.argv)>2 else root/"recomputed"/"summary"
    summarize(base,dest)
