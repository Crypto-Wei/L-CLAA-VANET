"""Read saved batch times. No new measurements or input changes. Python 3.9+."""
from collections import Counter
import csv
from decimal import Decimal as D
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
with (ROOT / "data/full/batch.csv").open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
if len(rows) != 180 or any(r["valid"] != "1" for r in rows):
    raise ValueError("Expected 180 valid pairs")
for i, row in enumerate(rows):
    row["slot"] = i % 6 + 1
    row["seq"] = D(row["sequential_ms"])
    row["agg"] = D(row["total_ms"])
    row["diff"] = row["seq"] - row["agg"]
    if int(row["rep"]) != i // 6 + 1:
        raise ValueError("Use the original row order in batch.csv")
    if abs(row["agg"] - D(row["aggregate_ms"]) - D(row["batch_verify_ms"])) > D("0.000000002"):
        raise ValueError("Inconsistent total time")

def stats(rr):
    a = mean(r["seq"] for r in rr)
    b = mean(r["agg"] for r in rr)
    return a-b, 100*(1-b/a), a/b, sum(r["diff"] > 0 for r in rr)

def describe(label, entries):
    avg, pct, factor, wins = stats(entries)
    med = median(r["diff"] for r in entries)
    print(f"{label}  平均差{avg:.3f}毫秒  中位數{med:.3f}毫秒  降幅{pct:.2f}%  加速{factor:.3f}倍  聚合較快{wins}/{len(entries)}")

print("第7.4節補充核算｜使用原始紀錄，表5仍計入全部原測回合。")
print("時間差以逐筆減聚合計算。降幅與倍率皆使用兩種流程各自的平均時間。")
for n in ("1","20","40","60","80","100"):
    rr = [row for row in rows if row["count"] == n]
    if len(rr)!=30 or {int(r["rep"]) for r in rr} != set(range(1,31)):
        raise ValueError("Expected 30 distinct rounds")
    describe(n+"筆",rr)
print()
r60 = [row for row in rows if row["count"] == "60"]
top = max(r60, key=lambda r: r["diff"])
print(f'60筆最大差出現在第{top["rep"]}回合。逐筆{top["seq"]:.3f}毫秒，聚合{top["agg"]:.3f}毫秒，相差{top["diff"]:.3f}毫秒。')
describe("60筆暫不計入最大差的回合", [r for r in r60 if r is not top])
print("此項只檢查單一回合的影響。原始資料與報告統計均保留該回合，計時紀錄不足以判斷原因。")
print()
r100 = [r for r in rows if r["count"] == "100"]
by_order = [[r for r in r100 if r["order"]==o] for o in ("S-A","A-S")]
for name, rs in zip(("先逐筆","先聚合"),by_order):
    slots = "、".join(f"第{k}位{v}次" for k,v in sorted(Counter(r["slot"] for r in rs).items()))
    print(f"100筆{name}共{len(rs)}次。平均省時{stats(rs)[0]:.9f}毫秒，在每回合六種批次中的測量位置為{slots}。")
d = abs(stats(by_order[0])[0]-stats(by_order[1])[0])
print(f"以未捨入值計算，兩組平均省時相差{d:.9f}毫秒，取至小數點後三位為{d:.3f}毫秒。")
print("兩種流程的先後順序與批次在該回合的量測位置一起改變。這一分組比較只能描述兩組差異。")
for tag,part in (("前15回合",r100[:15]),("後15回合",r100[15:])):
    describe("100筆"+tag,part)
print(f"前、後半段的省時比例相差{abs(stats(r100[:15])[1]-stats(r100[15:])[1]):.2f}個百分點。")
