[專題首頁](../README.md) · [安裝與編譯](INSTALLATION.md) · [17頁定稿](Final_Report.pdf)

# 測試、驗證與實驗重現

第1節用Python 3.9以上版本核對既有資料。第2至5節重做原測的功能驗證與效能量測，第6節說明如何重做補測，第7節列出定稿、原稿和資料檔的對應位置。每組指令均從專案根目錄開始執行。

| 查核目標 | 輸入 | 預期結果 | 已保存的實測證據 |
|---|---|---|---|
| 原測數據 | 5份原始CSV、公開樣本、紀錄與校驗清單 | 4份統計表相符 | [統計表](../data/summary/) · [統計截圖](../data/screens/terminal-results.png) |
| 補測驗章 | 3組系統、30組通報、6種批次 | 2,160次配對，100筆時360次均以聚合較快 | [原始紀錄](../L-CLAA-data/experiment/runs/primary/) · [表6](../L-CLAA-data/summary/by_count.csv) |
| 補測封裝 | 每批100筆，兩種格式各60次 | 120次解碼及驗章均通過，單矩陣少傳49.90% | [逐組統計](../L-CLAA-data/summary/wire_set.csv) · [表9](../L-CLAA-data/summary/by_format.csv) |
| C++功能 | 新產生的身分、金鑰與訊息 | 兩種規模各25/25通過 | [縮小規模](../data/test-small.log) · [完整規模](../data/test-full.log) |
| Python公開驗證 | 公開矩陣、3個單筆封包、1個聚合封包 | 逐筆等式、向量加總與整批等式皆成立 | [固定樣本](../data/example/) · [執行截圖](../data/screens/terminal-test.png) |
| NTL與GMP驗算 | 測試期間產生的矩陣、金鑰與簽章 | 完整規模的1,536及512個驗章座標相符 | [報告圖3](../data/screens/terminal-full.png) |
| 效能與封裝 | 100輛車，每輛10則訊息 | 1,000筆簽章、180回合與6種封裝均通過 | [執行紀錄](../data/bench-full.log) · [原始CSV](../data/full/) |

## 1. 一次核對原測與補測

```sh
python3 tools/verify_results.py --all
```

這個指令檢查根目錄[校驗清單](../SHA256SUMS)中的檔案，再將[獨立ZIP](L-CLAA-data.zip)與[L-CLAA-data目錄](../L-CLAA-data/)逐檔比對，確認其與原專案共用的25個檔案內容一致。接著執行[補測核對程式](../L-CLAA-data/recheck.py)，核對事前計畫、公開樣本、配對及封裝紀錄，重建12張統計表和離線核對頁。預期最後一行如下。

```text
[PASS] Baseline and supplementary results verified. No new benchmark was run.
```

下載獨立ZIP後，使用者可在解開的`L-CLAA-data`目錄直接執行`python3 recheck.py`或開啟`數據核對.html`。完整輸出見[核對結果](../L-CLAA-data/核對結果.txt)。資料包保留補測當時使用的程式與目錄，單獨解壓也能運作。

### 只重算原測與核對全專案檔案

```sh
python3 tools/verify_results.py --checksums
```

[查核程式](../tools/verify_results.py)先核對`SHA256SUMS`所列檔案，再執行獨立的Python驗證、讀取兩種規模的紀錄及效能紀錄，最後在暫存目錄重算統計表。末段輸出如下。

```text
[PASS] 100 keys, 1000 signatures, 180 paired runs; 4 summary files match.
100 messages | 173.728 ms -> 41.625 ms | 76.04% less time
100 messages | 230,414,800 B -> 210,138,412 B | 8.80% fewer bytes
[PASS] Report data verified. No new benchmark was run.
```

若要保留重算檔案供逐列檢視，可另執行下列指令。

```sh
python3 tools/summarize.py
diff -r data/summary recomputed/summary
```

`diff`沒有輸出表示檔案內容相同。不同Python版本可能在浮點數末位出現差異，查核程式以絕對容差2×10⁻⁸、相對容差10⁻¹²比對統計值。樣本數、位元組數和文字欄位須完全相符。

![報告原始CSV的單筆與配對統計輸出](../data/screens/terminal-results.png)

## 2. 執行C++功能測試

macOS快速示範只需執行`./run_demo.command`，會重新編譯一般版、執行縮小規模的25項測試，再以Python查核隨附的固定樣本。若要分開測試兩種規模，可手動執行下列指令。

```sh
make
./lclaa test small
./lclaa test full
```

對應的結果行如下。`n`是矩陣的列數。

```text
RESULT: 25/25 passed  |  n=8  |  NO FAILURES
RESULT: 25/25 passed  |  n=512  |  NO FAILURES
```

[測試程式](../tests/checks.hpp)每次重新產生2輛車的註冊資料，使用3個假名與3筆簽章。下表的編號與終端機輸出一致。

| 編號 | 輸入與操作 | 通過條件 |
|---|---|---|
| 01 | TA產生公開矩陣與陷門 | 核對陷門關係成立 |
| 02–03 | 同一車輛使用兩個序號，另一輛使用一個 | 3個假名彼此不同，相同輸入可重現，TA能查回各車 |
| 04–06 | 正確、驗證值錯誤及逾時的申請 | 僅接受正確申請 |
| 07–08 | 正確與變動後的部分私鑰 | 正確金鑰滿足兩個矩陣關係，變動後被拒絕 |
| 09–13 | 3筆有效簽章，另分別變更訊息、承諾、回應、公鑰 | 有效簽章通過，4種不一致資料均被拒絕 |
| 14–15 | 時差5秒、6秒、未來時間及超出範數的向量 | 時差5秒通過，其他情形被拒絕 |
| 16–18 | 有效聚合、變更後的訊息及加總向量 | 有效聚合通過，另兩批被拒絕 |
| 19–20 | 混合批次、過期批次、空批次 | 混合批次只保留1筆合格資料，無合格項目時拒絕 |
| 21–22 | 聚合封包與單筆封包分別編碼、還原 | 還原後均通過驗章，聚合封包重新編碼後位元組相同 |
| 23–25 | 公鑰欄位不一致、截短、尾端多出位元組 | 解碼時全部拒絕 |

`[PASS]`也會出現在預期拒絕的案例中，表示程式做出了正確判定。記憶體與未定義行為檢測採縮小規模，另見[檢測紀錄](../data/sanitizers.log)。

## 3. 以Python獨立核對公開樣本

```sh
python3 tests/verify_public.py --details
```

[Python程式](../tests/verify_public.py)只讀取`data/example/`的`A.bin`、`signed0.bin`、`signed1.bin`、`signed2.bin`與`batch.bin`。它依小端序解析公開欄位，重算H₂、H₃與H₄，核對個別範數、驗章等式、聚合前後保留的欄位及回應向量的整數和。

```text
[PASS] Python independent check | H2,H3,H4 | 3 signatures | exact sum | 1 batch
```

固定樣本的第一個座標為`(1,656 + 2,131 + 609) mod 4,096 = 300`。最後一行應為下列8個座標。

```text
A z_agg mod q = [300, 1218, 3850, 3834, 1189, 2739, 534, 2953]
```

若要確認Python也能讀取新產生的C++封包，請選用新的輸出目錄。只有`small`支援輸出公開樣本。

```sh
./lclaa test small my-example
python3 tests/verify_public.py my-example --details
```

新樣本的假名、向量與座標會改變，預期驗證仍通過。請保留`data/example/`供查核原報告。

## 4. 重現定稿第9頁圖3的大整數核對

依[安裝指南](INSTALLATION.md)建置`lclaa-ntl`後執行下列指令。

```sh
./lclaa-ntl test small
./lclaa-ntl test full
```

[大整數核對程式](../tests/oracle.hpp)以NTL的`ZZ`及GMP後端累加，再取模。它沿用主程式產生的挑戰向量，獨立核對矩陣乘積。Python則能另外重算公開樣本的雜湊值。

| 規模 | X與U每個矩陣 | 式(6)單筆驗章 | 式(7)整批驗章 |
|---|---:|---:|---:|
| small | 全部64個元素 | 3 × 8 = 24個座標 | 8個座標 |
| full | 各抽核64個元素 | 3 × 512 = 1,536個座標 | 512個座標 |

```text
NTL 11.6.0 / GMP 6.3.0: exact integer reference
[PASS] X and U: 64 entries per matrix
[PASS] Eq. 6: 1536 coordinates | Eq. 7: 512 coordinates
RESULT: 25/25 passed  |  n=512  |  NO FAILURES
```

[縮小規模截圖](../data/screens/terminal-test.png)同時列出大整數核對與Python結果。[完整規模截圖](../data/screens/terminal-full.png)使用`lclaa-ntl test full`。一般版及快速示範不會列出大整數核對行。

## 5. 重新執行原測

```sh
make
./lclaa bench full my-run
python3 tools/summarize.py my-run my-summary
```

報告原始實驗自[開始](../data/bench-start-utc.txt)至[結束](../data/bench-end-utc.txt)約3分46秒。程式在建立參數與核發金鑰時可能需等待。若`my-run`已含`single.csv`，請改用新的目錄名稱，並在統計指令中同步更新路徑。

```text
RESULT: 100 keys | 1000 signatures | 180 paired runs | ALL PASS
[PASS] Pairing, time identities, frame sizes and validation flags.
```

第一行來自C++計時程式，第二行來自Python統計工具。以相同格式與訊息長度重跑時，應核對樣本數、6種批次、有效旗標及封裝長度。亂數、取樣次數與系統負載會改變毫秒數及加速倍率。可用以下指令單獨核對不隨計時變動的欄位。

```sh
diff data/full/wire.csv my-run/wire.csv
```

若已安裝繪圖套件，可以`.venv/bin/python tools/plot.py my-run my-summary`重畫本次實驗的圖表。原始報告圖表保留在`data/figures/`。

## 6. 重做三組補測

核對定稿的數字只需第1節。若要取得另一組量測，請依[安裝指南](INSTALLATION.md)準備macOS與C++20環境，為結果使用新目錄。完整量測分三次啟動，過程會重新建立系統、車輛金鑰與簽章。

```sh
cd L-CLAA-data/experiment
make study
bash run-groups.sh new-results
cd ..
python3 summarize.py experiment/new-results --export new-tables
```

每次啟動應產生以下結果行，三次合計3,000筆簽章、2,160筆驗章配對和120筆封裝觀測。程式在配對計時後才進行封裝量測。新量測的時間會隨隨機取樣與電腦負載變動。

```text
RESULT: 100 keys | 1000 signatures | 720 timed pairs | 40 frames | ALL PASS
```

- [第1組](../L-CLAA-data/experiment/runs/primary/group-1/)、[第2組](../L-CLAA-data/experiment/runs/primary/group-2/)及[第3組](../L-CLAA-data/experiment/runs/primary/group-3/)各有6份CSV。`pairs.csv`列出兩條驗章路徑的先後、時間與批次大小。`wire.csv`記錄封裝、編碼、解碼與解碼後的驗章。
- 每組的`keys.csv`只有組別、車號、三段計時及有效旗標。`setup.csv`與`sets.csv`保存參數及可比對的摘要。車輛簽章的輸入設計另見[合成通報](../L-CLAA-data/data/payloads.csv)。
- 核對封包長度時比較`wire.csv`的`bundle_bytes`。兩種格式的`individual_bytes`均為原測雙矩陣逐筆封裝總長。用`python3 L-CLAA-data/tests/verify_x.py`可從專案根目錄核對小型單矩陣樣本及還原後的雙矩陣封包。
- [離線核對頁](../L-CLAA-data/數據核對.html)可於下載後直接開啟。[補測說明](../L-CLAA-data/README.txt)另列出標頭檔比對、測試樣本重建與逐表重算方式。

## 7. 定稿、原測稿與原始資料對照

[定稿](Final_Report.pdf)共17頁，以下使用印在頁尾的頁碼。PDF閱讀器將封面列為第1頁，因此內頁第9頁是檔案中的第10頁。[10頁原測稿](archive/Report_v1.0.0.pdf)與v1.0.0的配對量測供核對早期結果。

| 定稿內頁 | 10頁原測稿 | 核對內容與原始資料 |
|---|---|---|
| 4–5，表1 | 1–2 | 研究問題與文獻對照，見[引用來源](CONTRIBUTIONS.md) |
| 6–7，圖1、圖2 | 3–4 | [架構](images/architecture.png)、[驗章流程](images/verification.png)和[協定程式](../src/protocol.hpp) |
| 8，表2 | 5 | [參數](../src/core.hpp)與[完整規模設定](../data/full/setup.csv) |
| 9，表3、圖3 | 6 | [大整數核對](../data/test-full.log)、[公開樣本](../data/example/) |
| 10，表4 | 7 | [25項功能測試](../tests/checks.hpp)及[實作範圍](IMPLEMENTATION.md) |
| 11，表5、圖4 | 8 | [金鑰計時](../data/full/keys.csv)、[單筆計時](../data/full/single.csv)、[原測配對](../data/full/batch.csv) |
| 12，表6 | 補測新增 | [六種批次](../L-CLAA-data/summary/by_count.csv)、[分組統計](../L-CLAA-data/summary/by_system.csv)、[順序比較](../L-CLAA-data/summary/order_pairs.csv)、[原測極端回合](../L-CLAA-data/summary/baseline_leave_one_out.csv) |
| 13，表7、圖5 | 9，表6、圖5 | [原測封裝](../data/full/wire.csv)、[文獻估值](../data/summary/bytes.csv) |
| 14，表8、表9 | 定稿新增 | [欄位差額](../L-CLAA-data/baseline.py)、[封裝格式統計](../L-CLAA-data/summary/by_format.csv)及[單矩陣樣本](../L-CLAA-data/data/example/batch-x.bin) |
| 15–16 | 10 | 研究結論、[個人貢獻、AI協助與文獻](CONTRIBUTIONS.md) |

要核對表5最後一列，請在[原測配對紀錄](../data/full/batch.csv)中篩選`count=100`，再按`rep`排列30回合。可在[核對結果](../L-CLAA-data/核對結果.txt)的「100筆配對時間」查看逐筆、聚合與時間差。

統計表另保留[各項運算](../data/summary/operations.csv)與[取樣次數分布](../data/summary/attempts.csv)。樣本標準差使用N−1作分母，P95取升冪排序後第⌈0.95N⌉筆。加速倍率為逐筆平均時間除以聚合平均總時間，降幅為1減去上述倍率的倒數。所有回合均納入計算。
