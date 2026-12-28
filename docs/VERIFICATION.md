[專題首頁](../README.md) · [安裝與編譯](INSTALLATION.md) · [10頁技術報告](Final_Report.pdf)

# 測試、驗證與實驗重現

要查核報告中的數字，先執行第1節。要測試程式能否處理新資料，可依第2至5節進行。所有指令都從專案根目錄執行。

| 查核目標 | 輸入 | 預期結果 | 已保存的實測證據 |
|---|---|---|---|
| 報告數據 | 5份原始CSV、公開樣本、紀錄與校驗清單 | 4份統計表相符 | [統計表](../data/summary/) · [統計截圖](../data/screens/terminal-results.png) |
| C++功能 | 新產生的身分、金鑰與訊息 | 兩種規模各25/25通過 | [縮小規模](../data/test-small.log) · [完整規模](../data/test-full.log) |
| Python公開驗證 | 公開矩陣、3個單筆封包、1個聚合封包 | 逐筆等式、向量加總與整批等式皆成立 | [固定樣本](../data/example/) · [執行截圖](../data/screens/terminal-test.png) |
| NTL與GMP驗算 | 測試期間產生的矩陣、金鑰與簽章 | 完整規模的1,536及512個驗章座標相符 | [報告圖3](../data/screens/terminal-full.png) |
| 效能與封裝 | 100輛車，每輛10則訊息 | 1,000筆簽章、180回合與6種封裝均通過 | [執行紀錄](../data/bench-full.log) · [原始CSV](../data/full/) |

## 1. 核對報告中的固定資料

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

## 4. 重現第6頁圖3的大整數核對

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

## 5. 重新量測效能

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

## 6. 從報告追查原始資料

| 報告位置 | 可直接核對的內容 | 程式與資料 |
|---|---|---|
| 第3、4頁圖1與圖2 | 角色、金鑰與兩條驗章路徑 | [架構圖](images/architecture.png) · [流程圖](images/verification.png) · [協定程式](../src/protocol.hpp) |
| 第5頁表2 | 參數、時間窗及取樣設定 | [參數設定](../src/core.hpp) · [執行設定](../data/full/setup.csv) |
| 第6頁表3與圖3 | 測試統計、大整數驗算與固定範例 | [測試紀錄](../data/test-full.log) · [公開樣本](../data/example/) |
| 第7頁表4 | 安全需求與功能測試對應 | [25項測試](../tests/checks.hpp) |
| 第8頁表5與圖4 | 金鑰、簽章、驗章及6種批次 | [金鑰](../data/full/keys.csv) · [單筆](../data/full/single.csv) · [各回合](../data/full/batch.csv) · [統計](../data/summary/batch_summary.csv) |
| 第9頁表6與圖5 | 編碼後資料量及原論文估算 | [原始長度](../data/full/wire.csv) · [對照表](../data/summary/bytes.csv) |
| 第10頁 | 個人貢獻、AI協助及文獻 | [貢獻與引用](CONTRIBUTIONS.md) |

統計表另保留[各項運算](../data/summary/operations.csv)與[取樣次數分布](../data/summary/attempts.csv)。樣本標準差使用N−1作分母，P95取升冪排序後第⌈0.95N⌉筆。加速倍率為逐筆平均時間除以聚合平均總時間，降幅為1減去上述倍率的倒數。所有回合均納入計算。
