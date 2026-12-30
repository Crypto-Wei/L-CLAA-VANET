"""Read-only calculation for a portable, offline view of all 30 sets per size.
Run python3 -B inspect_tables.py > new_view.html to produce a separate copy.
"""
from pathlib import Path
import sys
from html import escape
from decimal import Decimal as D
from check_runs import SETS,GROUPS,SIZES,validate,readrows
from summarize import make_tables,timings,by
ROOT=Path(__file__).resolve().parent
def page(obs,tables):
    toc=['<a href="#wire">封裝</a>','<a href="#sensitive">60筆原測</a>']
    toc+=['<a href="#n%d">%d筆</a>'%(c,c) for c in SIZES[::-1]]
    buf=[]
    emit=buf.append
    emit("""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>L-CLAA｜補測數據核對</title>
<style>
:root{--blue:#15314d;--green:#006861;--line:#cad8dd}
*{box-sizing:border-box}html{scroll-padding-top:5rem}body{margin:0 auto;padding:0 4vw 4em;background:#f6f8fa;color:#172f42;font:18px/1.6 "Times New Roman","DFKai-SB","BiauKai","Kaiti TC",serif;max-width:1110px}
header{padding:2.2em 0 .65em}header small{font-weight:bold;letter-spacing:.08em;color:var(--green)}
h1,h2,h3{margin:.3em 0;line-height:1.3;color:var(--blue)}h1{font-size:2.25em}h2{font-size:1.55em}h3{font-size:1.09em}
a{color:#075c80;text-underline-offset:3px}p{margin:.65em 0}
nav{position:sticky;z-index:2;top:0;background:var(--blue);display:flex;overflow-x:auto;padding:.25em .35em}
nav a{white-space:nowrap;color:white;padding:.42em .86em;text-decoration:none}
nav a:hover,nav a:focus{background:#17635f;text-decoration:underline}
section{margin-top:1.5em;background:white;border:1px solid var(--line);padding:1.36em 1.5em;border-top:4px solid var(--green)}
.scroll{overflow-x:auto;margin:.6em 0}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:.36em .56em;text-align:right;white-space:nowrap;border-bottom:1px solid #d9e2e5}
th{background:#ecf1f5;color:var(--blue)}tr th:first-child,tr td:first-child{text-align:left}
tbody tr:hover{background:#f5f8f9}.fine{font-size:.93em;color:#425e6e}
details{border-top:1px solid var(--line);margin-top:.8em}summary{cursor:pointer;font-weight:bold;padding:.64em 0;color:var(--green)}
details[open] summary{background:#f0f8f7;padding-left:.55em}
strong{color:var(--green)}.formula{color:var(--blue);border-left:3px solid var(--green);padding:.44em 1em;background:#f0f7f6}
@media(max-width:600px){body{font-size:16px}h1{font-size:1.74em}section{padding:1em}nav a{padding:.4em .68em}}
@media print{nav{display:none}body{background:white;font-size:11pt;padding:0}section{break-inside:avoid;border:none}details{break-inside:avoid}.scroll{overflow:visible}}
</style></head><body><header><small>L-CLAA &nbsp; / &nbsp; 2026.12.29</small><h1>驗章與封裝數據核對</h1>
<p>先選批次大小，再展開系統1、2或3查看各序號的12次計時結果。這份離線頁面由資料包內的CSV產生，不會連網或儲存閱讀紀錄。</p></header>""")
    emit("<nav aria-label='頁內導覽'>"+''.join(toc)+"</nav><main>")
    def table(head,rows):
        h=lambda v:escape(str(v))
        emit('<div class="scroll"><table><thead><tr>'+''.join('<th scope="col">'+h(s)+'</th>' for s in head)+'</tr></thead><tbody>')
        for r in rows:
            emit('<tr>'+''.join('<td>'+h(s)+'</td>' for s in r)+'</tr>')
        emit('</tbody></table></div>')
    def link(path,label):
        return f'<a href="{path}">{label}</a>'
    a,b=tables["by_format"]
    old=a["bundle_bytes"];new=b["bundle_bytes"]
    model=100*(512*512*25//8+512*25//8+24)+25600*25//8
    x25=100*512*512*25//8
    x32=100*512*512*4
    emit('<section id="wire"><h2>100筆合成一包，少傳一個矩陣能省多少？</h2>')
    emit('<p>兩種格式都用32位元儲存一個矩陣元素。XU傳送兩個矩陣，X只傳一個，接收端依假名與X重建U。</p>')
    table(["格式","次數","位元組","編碼（毫秒）","解碼（毫秒）","解碼後驗章（毫秒）"],
        [[r["format"],r["n"],f'{r["bundle_bytes"]:,}',*(f"{r[k]:.3f}" for k in ("encode_ms","decode_ms","verify_ms"))] for r in (a,b)])
    emit(f'<p class="formula">100 × 512 × 512 × 4 = {old-new:,}位元組。以XU的聚合長度為分母，改傳X少了<strong>{100*D(old-new)/old:.2f}%</strong>。</p>')
    emit('<details><summary>核算表8和表9中的公鑰差額</summary>')
    table(['項目','文獻估值','實測X','實測XU'],[[k,*(f'{i:,}' for i in v)] for k,v in [
        ("公鑰矩陣",[x25,x32,2*x32]),("其餘欄位",[model-x25,new-x32,old-2*x32]),("總長度",[model,new,old])]])
    emit(f'<p>公鑰差額為{2*x32:,}減{x25:,}，合計{2*x32-x25:,}位元組。用這個差額除以總長度差額{old-model:,}，公鑰占比為{100*D(2*x32-x25)/(old-model):.2f}%。</p></details>')
    emit('<p class="fine">以上採算術平均。兩種格式各量測60次，時間不併入下方的主實驗。'+link('summary/wire_set.csv','各序號的封裝紀錄')+'</p></section>')
    oldrows=by(readrows(ROOT/'data/full/batch.csv'),count=60)
    worst=max(oldrows,key=lambda x:D(x["sequential_ms"])-D(x["total_ms"]))
    sub=[r for r in oldrows if r is not worst]
    emit('<section id="sensitive"><h2>原測的60筆結果受哪個回合影響？</h2>')
    emit(f'<p>第{worst["rep"]}回合的時間差最大。下表用相同公式計算兩次，正式統計保留全部30回合。</p>')
    vals=[]
    for label,v in [('全部回合',timings(oldrows)),('暫略第'+worst['rep']+'回合',timings(sub))]:
        vals.append([label,v['n'],f'{v["saving_ms"]:.3f}',f'{v["median_saving_ms"]:.3f}',f'{v["reduction_pct"]:.2f}%',f'{v["wins"]}/{v["n"]}'])
    table(["計算範圍","回合","平均省時（毫秒）","中位數（毫秒）","降幅","較快次數"],vals)
    emit('<p class="fine">'+link('data/full/batch.csv','原測180次配對')+' · '+link('summary/baseline_leave_one_out.csv','每次略去一個回合的重算結果')+'</p></section>')
    def nums(r):
        return [r["n"],f'{r["sequential_ms"]:.3f}',f'{r["total_ms"]:.3f}',f'{r["saving_ms"]:.3f}',f'{r["reduction_pct"]:.2f}%',f'{r["wins"]}/{r["n"]}']
    headers=["範圍","次數","逐筆","聚合","平均省時","降幅","聚合較快"]
    for n in SIZES[::-1]:
        pooled=next(r for r in tables["by_count"] if r["count"]==n)
        emit(f'<section id="n{n}"><h2>補測每批{n}筆</h2>')
        emit(f'<p>30個序號組中，{pooled["sets_positive"]}組的聚合平均耗時較短。各組降幅從<strong>{pooled["min_set_pct"]:.2f}%</strong>到<strong>{pooled["max_set_pct"]:.2f}%</strong>，負值表示聚合較慢。</p>')
        sysrows=[r for r in tables['by_system'] if r['count']==n]
        table(headers,[[f'系統{r["group"]}',*nums(r)] for r in sysrows]+[["合計",*nums(pooled)]])
        emit('<p class="fine">表中時間均以毫秒計。降幅為兩欄平均時間之差除以逐筆平均時間，各列使用未捨入數值計算。</p>')
        for g in GROUPS:
            emit(f'<details><summary>系統{g}的10個序號組</summary>')
            sub=[r for r in tables["by_set"] if r["group"]==g and r["count"]==n]
            table(["序號"]+headers[1:],[[r["set"],*nums(r)] for r in sub])
            emit('<p class="fine">每個序號組量測12次。六個位置各量測兩次，兩次的路徑先後互換。'+link(f"experiment/runs/primary/group-{g}/pairs.csv",f'系統{g}原始紀錄')+'</p></details>')
        emit('</section>')
    emit('<p class="fine">同系統的10個序號共用車輛金鑰。計時包括路側篩選、向量加總及伺服器驗章，不含封裝、傳輸與等待。閱讀說明見'+link("README.txt","README.txt")+'。</p></main></body></html>')
    return "\n".join(buf)+"\n"
if __name__=="__main__":
    raw=validate(ROOT/"experiment/runs/primary")
    sys.stdout.buffer.write(page(raw,make_tables(raw)).encode("utf-8"))
