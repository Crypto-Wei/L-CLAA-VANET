#!/usr/bin/env python3
"""Run Python 3.9+ from any directory. Existing files are read, never modified."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from datetime import datetime
from decimal import Decimal as D
import runpy
from check_runs import check, checkhashes, validate, filehash, readrows, GROUPS
from summarize import render_table, make_tables, display
import baseline

ROOT=Path(__file__).resolve().parent
EXP=ROOT/"experiment"
M=EXP/"runs"/"primary"

def go():
    nb=checkhashes(ROOT,ROOT/"SHA256SUMS")
    for name in ["README.txt","baseline.py","data/example/batch-x.bin","experiment/src/study.cpp","summary/by_set.csv"]:
        check("  "+name+"\n" in (ROOT/"SHA256SUMS").read_text(),name)
    check(checkhashes(EXP,EXP/"meta/plan.sha256")==9,"pre-run file list")
    common=sorted((ROOT/'src').glob('*.hpp'))
    check(len(common)==5 and all(filehash(f)==filehash(EXP/"src"/f.name) for f in common),"baseline source")
    print(f"已核對總清單中的{nb}個檔案。補測計畫與程式的9筆校驗值相符，兩次量測共用的5個標頭檔內容相同。")
    def date(path):
        return datetime.strptime(path.read_text().strip(),"%Y-%m-%dT%H:%M:%SZ")
    prev=date(EXP/"meta/planned-utc.txt")
    for g in GROUPS:
        start,end=[date(M/(name+f"-{g}.txt")) for name in ("start","end")]
        check(prev<=start<end,"timeline")
        prev=end
        log=(M/f"log-{g}.txt").read_text()
        check('RESULT: 100 keys | 1000 signatures | 720 timed pairs | 40 frames | ALL PASS' in log,"launch log")
        print(f"第{g}組  {start} 至 {end} UTC")
    print("\n一  2026年12月26日原測")
    baseline.main()
    print()
    runpy.run_path(str(ROOT/"sensitivity.py"), run_name="__main__")
    print("\n二  第6.2節縮小規模的公開樣本及兩種封裝")
    sys.path.insert(0,str(ROOT/"tests"))
    old=sys.argv[:]
    try:
        sys.argv=["verify_public.py","--details"]
        runpy.run_path(str(ROOT/"tests/verify_public.py"),run_name="__main__")
        runpy.run_path(str(ROOT/"tests/verify_x.py"),run_name="__main__")
    finally:
        sys.argv=old
        del sys.path[0]
    print("\n三  2026年12月29日補測")
    obs=validate(M)
    print("資料列數  "+"  ".join(f"{k} {len(rows)}" for k,rows in obs.items()))
    payloads=readrows(ROOT/"data/payloads.csv")
    check(len(payloads)==1000,"payload count")
    pm={}
    for r in payloads:
        car,j=int(r["car"]),int(r["set"])
        b=f"VANET|event=brake|lane={car%3+1}|speed={30+(car+j)%60}|seq={j}".encode("ascii").ljust(64,b" ")
        check(r["payload_hex"]==b.hex(),"traffic fields")
        pm[car,j]=b
    check(len(pm)==1000 and len(set(pm.values()))==600,"payload diversity")
    for j in range(1,11):
        check(len({pm[car,j] for car in range(1,101)})==60,"unique per sequence")
    print("每個系統的1,000個簽章位置對應600種不同的64位元組訊息。各序號有100筆簽章和60種訊息內容。")
    print("每個系統及公鑰集的摘要值均不同，30組承諾值摘要也各不相同。")
    print("已核對12回合的起始車輛、序號排位、批次排位與兩種先後順序。")
    tables=make_tables(obs)
    for name,rows in tables.items():
        check(render_table(rows)==(ROOT/"summary"/(name+".csv")).read_bytes(),"summary failed "+name)
    from inspect_tables import page
    check(page(obs,tables).encode("utf-8")== (ROOT/"數據核對.html").read_bytes(),"offline page")
    display(tables)
    loo=[r for r in tables["baseline_leave_one_out"] if r["count"]==60]
    check(len(loo)==30,"omission count")
    l=min(loo,key=lambda r:r["saving_ms"]);h=max(loo,key=lambda r:r["saving_ms"])
    print(f'原測60筆逐一暫略一回合，平均省時從{l["saving_ms"]:.3f}到{h["saving_ms"]:.3f}毫秒。')
    print(f"PASS  全數核對{len(tables)}張統計表。此指令只重算既有數據，重新計時請依README.txt操作。")

if __name__=="__main__":
    go()
