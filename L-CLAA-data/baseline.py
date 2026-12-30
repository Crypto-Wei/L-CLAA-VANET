"""Read the supplied measurements and recompute the report's descriptive statistics.
Python 3.9+ with the standard library. No network, writes or recompilation.
"""
from pathlib import Path
from decimal import Decimal as D
from statistics import mean, median, stdev
import csv
import hashlib
import re

ROOT = Path(__file__).resolve().parent

def check(condition, msg):
    if not condition:
        raise ValueError(msg)

def rows(name):
    with (ROOT / 'data' / 'full' / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))

def averages(batch, col):
    return mean(D(r[col]) for r in batch)

def main():
    files = (ROOT / 'BASELINE.sha256').read_text(encoding='utf-8').splitlines()
    check(len(files)==len(set(line.split('  ',1)[1] for line in files))==10,'10 distinct files')
    for line in files:
        digest, name = line.split('  ', 1)
        filepath = ROOT / name
        check(ROOT in filepath.resolve().parents, name)
        check(hashlib.sha256(filepath.read_bytes()).hexdigest() == digest, name)
    print("L-CLAA-VANET v1.0.0｜原測紀錄核對")
    print(f"已核對{len(files)}份資料的SHA-256校驗值。")
    for profile, one, group in [('small', 24, 8), ('full', 1536, 512)]:
        s = (ROOT / 'data' / ('test-' + profile + '.log')).read_text(encoding='utf-8')
        tests = re.findall(r'^\[PASS\]\s+([0-9]{2})\s+', s, re.MULTILINE)
        check(list(map(int,tests)) == list(range(1,26)), 'test ' + profile)
        check(f'Eq. 6: {one} coordinates | Eq. 7: {group} coordinates' in s, profile)
        check('25/25 passed' in s and 'NO FAILURES' in s, profile)
        print(f"{profile}紀錄含25項通過測試，逐筆與聚合各核對{one:,}和{group:,}個座標。")
    setup = rows('setup')[0]
    check([int(setup[k]) for k in ('n','m','q','k')] == [512,25600,2**25,512], 'setup')
    keys = rows('keys')
    signs = rows('single')
    check(len(keys) == 100 and {int(k['car']) for k in keys} == set(range(1,101)), 'cars')
    check(len(signs) == 1000 and {(int(x['car']),int(x['seq'])) for x in signs} == {(i,j) for i in range(1,101) for j in range(1,11)}, 'signs')
    check(all(x['valid']=='1' for x in keys+signs), 'valid')
    print('\n第7.2節｜單筆運算')
    print(f"核發部分私鑰{averages(keys,'ta_issue_ms'):,.3f}毫秒，簽章{averages(signs,'sign_ms'):.3f}毫秒，驗章{averages(signs,'verify_ms'):.3f}毫秒。")
    print(f"每筆簽章平均嘗試{averages(signs,'trials'):.3f}次。")
    batch = rows('batch')
    counts = [1,20,40,60,80,100]
    check(len(batch)==180, 'batch count')
    print('\n表5與圖4｜各欄為30回合平均時間（毫秒），SD為樣本標準差')
    print('筆數  逐筆平均   逐筆SD     RSU      AS      聚合平均   聚合SD   加速倍率  時間降幅')
    pair_stats = []
    for n in counts:
        sub = sorted([r for r in batch if int(r['count'])==n],key=lambda r:int(r['rep']))
        check(len(sub)==30, '30 rounds')
        diffs = []
        for i,r in enumerate(sub):
            check(r['valid']=='1' and int(r['rep'])==i+1, 'rep')
            check(r['order']==('S-A' if i%2==0 else 'A-S'), 'order')
            check(int(r['first_car'])==1+(i*17)%100, 'first car')
            check(D(r['aggregate_ms'])+D(r['batch_verify_ms'])==D(r['total_ms']), 'total')
            diffs.append(D(r['sequential_ms'])-D(r['total_ms']))
        seq,rsu,server,total = [averages(sub,c) for c in ('sequential_ms','aggregate_ms','batch_verify_ms','total_ms')]
        s1,s2 = [stdev(D(r[c]) for r in sub) for c in ['sequential_ms','total_ms']]
        check(mean(diffs)==seq-total or abs(mean(diffs)-(seq-total))<D('1e-19'), 'mean')
        win = sum(d>0 for d in diffs)
        print(f"{n:>3}  {seq:>9.3f} {s1:>9.3f} {rsu:>8.3f} {server:>8.3f} {total:>9.3f} {s2:>9.3f}  {seq/total:>7.3f}  {100*(1-total/seq):>7.2f}%")
        pair_stats.append((n,mean(diffs),median(diffs),min(diffs),max(diffs),win))
        if n==100:
            order1,order2=mean(diffs[::2]),mean(diffs[1::2])
            detail=[(i+1,r['order'],D(r['sequential_ms']),D(r['total_ms']),diffs[i]) for i,r in enumerate(sub)]
    print('\n原測的配對差值｜逐筆時間減聚合總時間（毫秒）')
    print('筆數    平均差   中位數    最小值   最大值    聚合較快')
    for n,av,mid,lo,hi,win in pair_stats:
        print(f"{n:>3}  {av:>8.3f} {mid:>8.3f} {lo:>8.3f} {hi:>9.3f}    {win}/30")
    print(f'100筆時，先逐筆平均省{order1:.3f}毫秒，先聚合平均省{order2:.3f}毫秒。')
    print('\n原測補充核算｜每批100筆。執行順序分組與時間先後分組分開計算。')
    print(f'依先後執行方法分組，平均節省時間相差{abs(order1-order2):.3f}毫秒。')
    def paired_stats(pairs):
        a = mean(row[2] for row in pairs)
        b = mean(row[3] for row in pairs)
        return a, b, a-b, 100*(a-b)/a
    for label,part in [('第1至15回合',detail[:15]),('第16至30回合',detail[15:]),('全部30回合',detail)]:
        x,y,diff,pct = paired_stats(part)
        print(f'{label}  逐筆{x:.3f}，聚合{y:.3f}，省下{diff:.3f}毫秒，降幅{pct:.2f}%。')
    omitted = [paired_stats(detail[:j]+detail[j+1:])[3] for j in range(30)]
    check(len(detail)==len(omitted)==30, 'leave one pair out')
    largest = max(abs(v-pct) for v in omitted)
    print(f'每次移除一組，依其餘29組的兩欄平均值重算降幅，範圍為{min(omitted):.2f}%至{max(omitted):.2f}%，最多偏離{largest:.2f}個百分點。')
    print('這是對單一配對的敏感程度。各組使用同一平台及同一批100筆簽章。')
    for lo in range(0,30,6):
        print('  '.join(f'去除{i+1:02d}得{omitted[i]:.3f}%' for i in range(lo,lo+6)))
    check(all([int(row['count']) for row in batch[j*6:j*6+6]]==counts[j%6:]+counts[:j%6] for j in range(30)), 'batch rotation')
    print('6種批次各5次排在首位。每種批次採兩種執行順序各15次。')
    print('\n表7與圖5｜實測封裝長度（位元組）')
    wire=rows('wire')
    check([int(r['count']) for r in wire]==counts,'wire sizes')
    # Each entry carries two 512 by 512 matrices of 32-bit words, a 512-element
    # commitment, pseudonym, timestamp, message length and message. The shared
    # block consists of a 12-byte frame header and a 25,600-element 64-bit vector.
    per=2*512*512*4+512*4+64+4+4+64
    block=12+25600*8
    for item in wire:
        n=int(item['count'])
        a,b=int(item['individual_bytes']),int(item['bundle_bytes'])
        check((a,b)==((per+block)*n,per*n+block) and item['decoded_valid']=='1','wire frame')
        print(f"{n:>3}  {a:>13,}  {b:>13,}  減少{a-b:>11,}  {D(a-b)*100/a:>7.3f}%")
    # Zhu and Guan, Tables IV–V. The estimate counts one 25-bit matrix per record.
    pa,pb=900824*100,820824*100+80000
    print(f'論文模型100筆逐筆{pa:,}，聚合{pb:,}，降幅{100*D(pa-pb)/pa:.3f}%。')
    print(f'實測聚合長度為模型的{D(b)/pb:.3f}倍，降幅相差{100*(D(a-b)/a-D(pa-pb)/pa):.3f}個百分點。')
    model=[100*512*512*25//8,100*512*25//8,100*(20+4),0,25600*25//8]
    actual=[100*2*512*512*4,100*512*4,100*(64+4),100*(4+64),block]
    check(sum(model)==pb and sum(actual)==b, 'accounting')
    print('\n表8｜每批100筆聚合封包，依序列出論文估值、實作值及差額（位元組）')
    for label,x,y in zip(['公鑰矩陣','承諾值','假名與時間戳','訊息長度與內容','共用向量與標頭'],model,actual):
        print(f"{label}  {x:,}  {y:,}  {y-x:,}")
    print(f"總差額{b-pb:,}位元組，公鑰欄位占{D(actual[0]-model[0])*100/(b-pb):.2f}%。")
    print('\n原測公鑰欄位核算｜先增加矩陣，再變更位元數。表9改採先改位元數的順序，兩者的總差額相等。')
    delta_count=100*512*512*25//8
    delta_bitwidth=2*100*512*512*(32-25)//8
    rest=sum(y-x for x,y in zip(model[1:],actual[1:]))
    check(delta_count+delta_bitwidth==actual[0]-model[0], 'public-key change')
    running=pb
    print(f'起始估值 {running:,}位元組')
    for label,increment in [('多計一個矩陣',delta_count),('兩個矩陣的每個元素多7位元',delta_bitwidth),('其餘四組欄位',rest)]:
        running+=increment
        print(f'{label}  增加{increment:,}，累計{running:,}位元組。')
    check(running==b and running-pb==sum(actual)-sum(model), 'old wire sum')
    print(f'公鑰差額為{delta_count+delta_bitwidth:,}，占聚合封包差額{running-pb:,}的{100*D(delta_count+delta_bitwidth)/(running-pb):.2f}%。')
    print(f'回應向量占單筆長度，論文估值{D(80000)*100/900824:.3f}%，實測{D(204800)*100/2304148:.3f}%。')
    print('以上中間長度是按指定順序推算的數值，最後的累計值與wire.csv一致。')
    print('\n表5原始紀錄｜100筆配對時間（毫秒），欄位依序為回合、順序、逐筆、聚合、差值')
    for i,order,x,y,diff in detail:
        print(f"{i:2}  {order}  {x:8.3f}  {y:7.3f}  {diff:8.3f}")
    print('\n核對完成。計算取自原有紀錄，未重新計時。')

if __name__=='__main__':
    main()

