"""Recalculate the supplementary measurements, with full precision up to display.
Usage: python3 summarize.py [FULL_RESULTS_DIRECTORY] [--export NEW_DIRECTORY]
"""
from pathlib import Path
import argparse,csv,io,sys
from decimal import Decimal as D
from itertools import product
from statistics import mean,median
from check_runs import SIZES, SETS, GROUPS, ORDERS, check, validate, readrows

ROOT=Path(__file__).resolve().parent
def m(rows,key):
    return mean(D(row[key]) for row in rows)
def by(rows,**fields):
    return [r for r in rows if all(r[k]==str(v) for k,v in fields.items())]
def timings(rows):
    s,a,b,t=[m(rows,k) for k in ("sequential_ms","aggregate_ms","batch_verify_ms","total_ms")]
    d=[D(x["sequential_ms"])-D(x["total_ms"]) for x in rows]
    return dict(n=len(rows),sequential_ms=s,rsu_ms=a,server_ms=b,total_ms=t,
                saving_ms=s-t,median_saving_ms=median(d),min_saving_ms=min(d),max_saving_ms=max(d),
                reduction_pct=100*(s-t)/s,speedup=s/t,wins=sum(v>0 for v in d),
                ties=sum(v==0 for v in d))
def codec(rows):
    b={int(r["bundle_bytes"]) for r in rows}
    check(len(b)==1,"bundle sizes")
    return dict(n=len(rows),bundle_bytes=next(iter(b)),
                encode_ms=m(rows,"encode_ms"),decode_ms=m(rows,"decode_ms"),verify_ms=m(rows,"verify_ms"),
                median_encode_ms=median(D(x["encode_ms"]) for x in rows),
                median_decode_ms=median(D(x["decode_ms"]) for x in rows),
                median_verify_ms=median(D(x["verify_ms"]) for x in rows))
def make_tables(obs):
    pairs=obs["pairs"]
    wire=obs["wire"]
    tables={k:[] for k in ("by_count","by_system","by_set","by_position","by_order","order_pairs","by_format","wire_system","wire_set","single_system")}
    for g in GROUPS:
        rows=by(obs["single"],group=g)
        tables["single_system"].append(dict(group=g,n=len(rows),sign_ms=m(rows,"sign_ms"),verify_ms=m(rows,"verify_ms"),
              mean_trials=m(rows,"trials"),max_trials=max(int(r["trials"]) for r in rows)))
    for n in SIZES:
        rows=by(pairs,count=n)
        sets=[]
        for g in GROUPS:
            x=by(rows,group=g)
            system=timings(x)
            tables["by_system"].append(dict(group=g,count=n,**system))
            for j in SETS:
                sub=by(x,set=j)
                val=timings(sub)
                sets.append(val["reduction_pct"])
                tables["by_set"].append(dict(group=g,set=j,count=n,**val))
                for pos in range(1,7):
                    here=by(sub,position=pos)
                    left,right=[by(here,order=o)[0] for o in ORDERS]
                    check(abs(int(left["round"])-int(right["round"]))==6,"matched rounds")
                    d1=D(left["sequential_ms"])-D(left["total_ms"])
                    d2=D(right["sequential_ms"])-D(right["total_ms"])
                    tables["order_pairs"].append(dict(group=g,set=j,count=n,position=pos,first_car=left["first_car"],
                        block_position=left["block_position"],sa_round=left["round"],as_round=right["round"],
                        sa_saving_ms=d1,as_saving_ms=d2,sa_minus_as_ms=d1-d2))
        for pos in range(1,7):
            for order in ORDERS:
                part=by(rows,position=pos,order=order)
                check(len(part)==30,"slot count")
                tables["by_position"].append(dict(count=n,position=pos,order=order,**timings(part)))
        for order in ORDERS:
            tables["by_order"].append(dict(count=n,order=order,**timings(by(rows,order=order))))
        stats=timings(rows)
        check(len(sets)==30 and stats["n"]==360,"set count")
        match=[x for x in tables["order_pairs"] if x["count"]==n]
        tables["by_count"].append(dict(count=n,**stats,min_set_pct=min(sets),median_set_pct=median(sets),
                                      max_set_pct=max(sets),sets_positive=sum(v>0 for v in sets),
                                      order_difference_ms=m(match,"sa_minus_as_ms"),
                                      median_order_difference_ms=median(x["sa_minus_as_ms"] for x in match)))
    for fmt in ("XU","X"):
        all_=by(wire,format=fmt)
        tables["by_format"].append(dict(format=fmt,**codec(all_)))
        for g in GROUPS:
            rows=by(all_,group=g)
            tables["wire_system"].append(dict(group=g,format=fmt,**codec(rows)))
            for j in SETS:
                tables["wire_set"].append(dict(group=g,set=j,format=fmt,**codec(by(rows,set=j))))
    # The 2026-12-26 series is a separate reference, never pooled with new runs.
    baseline=readrows(ROOT/"data/full/batch.csv")
    tables["baseline_leave_one_out"]=[]
    tables["without_one_system"]=[]
    for n in SIZES:
        orig=by(baseline,count=n)
        check(len(orig)==30,"baseline length")
        for skipped in orig:
            rows=[x for x in orig if x is not skipped]
            tables["baseline_leave_one_out"].append(dict(count=n,omitted_round=skipped["rep"],**timings(rows)))
        for group in GROUPS:
            sub=[x for x in by(pairs,count=n) if int(x["group"])!=group]
            tables["without_one_system"].append(dict(count=n,omitted_group=group,**timings(sub)))
    return tables

def render_table(rows):
    handle=io.StringIO()
    writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k:(format(v,".9f") if isinstance(v,D) else v) for k,v in row.items()})
    return handle.getvalue().encode("utf-8")

def display(t):
    print("表6  3次重新建置，每次10個序號，每種筆數各12回合。時間單位為毫秒。")
    print("筆數 逐筆平均 RSU平均 AS平均 聚合總平均 省時 降幅 30個序號組的降幅範圍 聚合較快回合數")
    for r in t["by_count"]:
        print("{count:3} {sequential_ms:8.3f} {rsu_ms:6.3f} {server_ms:6.3f} {total_ms:7.3f} {saving_ms:8.3f} {reduction_pct:6.2f}% {min_set_pct:6.2f}% 至 {max_set_pct:6.2f}% {wins:3}/{n}".format(**r))
    print("各系統分開計算，依據每種筆數的120次配對。")
    for r in t["by_system"]:
        print("系統{group}  {count:3}筆  {sequential_ms:8.3f}  {total_ms:7.3f}  {reduction_pct:6.2f}%  {wins:3}/{n}".format(**r))
    print("100筆固定序號、車序及位置，分別計算先逐筆與先聚合兩種順序的平均省時。")
    for r in t["by_order"]:
        if r["count"]==100:
            print("{order}  {n}回合  {saving_ms:.3f}毫秒  {reduction_pct:.2f}%".format(**r))
    print("先逐筆減先聚合，兩組平均省時相差{:+.3f}毫秒。".format(t["by_count"][-1]["order_difference_ms"]))
    print("表9  每次均含100筆。編碼、解碼與解碼後驗章獨立於表6。")
    for r in t["by_format"]:
        print("{format:2}  {n}次  {bundle_bytes:,}位元組  平均編碼{encode_ms:.3f}、解碼{decode_ms:.3f}、驗章{verify_ms:.3f}毫秒".format(**r))
    a,b=[x["bundle_bytes"] for x in t["by_format"]]
    model=100*(512*512*25//8+512*25//8+20+4)+25600*25//8
    delta_bits=100*512*512*(32-25)//8
    other=100*((512*4-512*25//8)+(64-20)+4+64)+(8*25600+12-25600*25//8)
    check(b==model+delta_bits+other and a-b==100*512*512*4,"byte decomposition")
    print(f"論文估值{model:,}，調整一個矩陣的位元數後推算為{model+delta_bits:,}，改用實作其餘欄位再增{other:,}，等於X的實測值。")
    print(f"X相對XU少{a-b:,}位元組，減少{100*D(a-b)/a:.2f}%。X仍較文獻估值多{b-model:,}位元組。")
    print(f"表8公鑰占總差額的{D(a-b+delta_bits)*100/(a-model):.2f}%。")
    print("所有正式觀測均納入。序號組共用各自系統的車輛金鑰，降幅是兩欄平均時間之差除以逐筆平均時間。")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("data",nargs="?",type=Path,default=ROOT/"experiment"/"runs"/"primary")
    ap.add_argument("--export",type=Path,help="Save descriptive CSV in a new directory")
    args=ap.parse_args()
    t=make_tables(validate(args.data))
    display(t)
    if args.export:
        args.export.mkdir(exist_ok=False)
        for name,rows in t.items():
            (args.export/(name+".csv")).write_bytes(render_table(rows))

if __name__=="__main__":
    main()
