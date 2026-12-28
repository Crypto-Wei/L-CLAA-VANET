# L-CLAA｜具條件式隱私保護之格基無憑證車載網路聚合認證機制實作與效能分析

**高等密碼學期末專題 · Advanced Cryptography Final Project · v1.0.0**  
Implementation and Performance Evaluation of Lattice-Based Certificateless Aggregate Authentication with Conditional Privacy Preservation for VANETs

[10頁技術報告](docs/Final_Report.pdf) · [安裝與編譯](docs/INSTALLATION.md) · [測試與重現](docs/VERIFICATION.md) · [論文與程式對照](docs/IMPLEMENTATION.md) · [個人貢獻與引用](docs/CONTRIBUTIONS.md)

5分鐘展示影片尚未發布，完成後將在此提供連結。

## 研究問題

當多輛車同時通報前方急煞，接收端要花多少時間確認每筆訊息？將多筆簽章合併後，傳輸量也會等比例下降嗎？

本專題以C++20模擬車載隨意網路（VANET），讓兩種驗章方式處理同一批已簽訊息。**每批100筆時，驗證時間減少76.04%，應用層封裝長度減少8.80%。** 聚合後，伺服器只需將公開矩陣乘上加總向量一次，但每筆訊息的公鑰和承諾值仍須傳送。

主要依據為D. Zhu與Y. Guan的[〈Lattice-Based Certificateless Aggregate Authentication Scheme With Conditional Privacy-Preserving for VANET〉](https://doi.org/10.1109/JIOT.2025.3623886)，刊於*IEEE Internet of Things Journal*，第12卷第24期，頁55486–55501，2025年。程式依第IV節的10個演算法實作主要流程。

## 系統架構與認證流程

![從TA核發部分私鑰、車輛簽章、RSU聚合到AS驗章，必要時由TA查詢身分](docs/images/architecture.png)

1. **可信任機構（TA）** 建立公開矩陣與格陷門，登錄車輛身分及假名，核對申請後核發部分私鑰。必要時可依假名查回註冊身分。
2. **車載單元（OBU）** 自選秘密值，核對TA的部分私鑰後組成完整金鑰，以假名簽署通報。此流程不需為每把公鑰另附憑證。
3. **路側單元（RSU）** 逐筆檢查時間戳與回應向量的範數，加總合格項目的回應向量。
4. **應用伺服器（AS）** 逐筆重算挑戰向量和公鑰乘積，再核對整批等式。整批驗章失敗時，無法直接指出出錯的那一筆。

![逐筆路徑對每筆執行矩陣乘法，聚合路徑由RSU加總後交給AS一次相乘](docs/images/verification.png)

## 快速執行

解壓後在`L-CLAA-VANET`目錄開啟終端機。若只想核對報告數字，使用Python 3標準函式庫即可。

```sh
python3 tools/verify_results.py --checksums
```

這個指令核對交付檔案的SHA-256、重算3筆公開簽章與1筆聚合簽章、檢查既有測試紀錄，並從5份原始CSV重建4份統計表。最後應顯示`[PASS] Report data verified. No new benchmark was run.`

在已安裝Xcode Command Line Tools的macOS上，可用以下指令實際編譯並執行兩種規模的測試。

```sh
make
./lclaa test small
./lclaa test full
```

兩次輸出都應包含`25/25 passed`。若要快速示範縮小規模與Python公開樣本，可執行`./run_demo.command`。重現下圖的大整數驗證另需NTL與GMP，請依[安裝指南](docs/INSTALLATION.md)建置`lclaa-ntl`。

## 正確性驗證

| 查核項目 | 實測結果 | 查核資料 |
|---|---|---|
| 縮小規模，n = 8 | 25/25通過 | [測試紀錄](data/test-small.log) |
| 完整規模，n = 512 | 25/25通過 | [測試紀錄](data/test-full.log) |
| Python獨立驗證 | 3筆單筆簽章及1筆聚合簽章通過，第一個聚合座標為300 | [公開樣本](data/example/) · [驗證程式](tests/verify_public.py) |
| NTL與GMP大整數核對 | 完整規模下，式(6)的1,536個座標與式(7)的512個座標相符 | [核對程式](tests/oracle.hpp) |
| 重新編碼與解碼 | 6種批次均可還原並通過聚合驗章 | [實測長度](data/full/wire.csv) |

<details>
<summary>查看報告第6頁圖3的完整終端機截圖</summary>

![完整規模的25項功能測試及NTL與GMP大整數核對結果](data/screens/terminal-full.png)

</details>

[驗證指南](docs/VERIFICATION.md)列出測試輸入、預期輸出、25項測試的編號，以及如何用新資料重做實驗。

## 安全性分析與範圍

| 情境 | 程式的判定與適用範圍 |
|---|---|
| 車輛更換假名 | TA能查回同一註冊身分。測試未評估旁觀者利用時間與位置關聯通報的能力。 |
| 申請或通報內容遭改動 | 受測的錯誤金鑰申請、訊息、簽章與公鑰均被拒絕。 |
| 通報延遲 | 距接收時刻5秒的通報通過，超過5秒或來自未來的通報被拒絕。時間窗內的重複通報未納入測試。 |
| 合併後的資料遭改動 | 受測的訊息或加總向量遭修改時，AS拒絕整批。AS依賴RSU執行前置檢查。 |

實驗假設TA妥善保管註冊資料與陷門，且金鑰核發通道受到保護。**功能測試只確認受測輸入的判定符合預期，無法證明此實作具備原論文的安全性。** 本專題使用合成資料及單機模擬，適合教學與重現實驗。完整討論見[技術報告](docs/Final_Report.pdf)第6.3節。

## 效能比較

100輛模擬車各簽署10筆64位元組的通報。1,000筆簽章平均耗時12.695毫秒，單筆驗章平均耗時1.636毫秒。批次實驗另取每車第一筆簽章，每種批次配對量測30回合，兩條路徑各先執行15次。

| 每批筆數 | 逐筆驗章（ms） | RSU處理（ms） | AS驗章（ms） | 聚合合計（ms） | 加速倍率 |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.677 | 0.034 | 1.660 | 1.693 | 0.990× |
| 20 | 34.004 | 0.600 | 8.700 | 9.300 | 3.656× |
| 40 | 67.813 | 1.172 | 16.143 | 17.315 | 3.916× |
| 60 | 105.661 | 1.764 | 23.498 | 25.262 | 4.183× |
| 80 | 138.285 | 2.560 | 31.023 | 33.583 | 4.118× |
| 100 | 173.728 | 3.054 | 38.571 | 41.625 | 4.174× |

![六種批次的平均處理時間與樣本標準差，100筆由173.728降至41.625毫秒](data/figures/batch.png)

每批只有1筆時，聚合多花約0.016毫秒。每批100筆時，即使計入RSU的篩選與加總，平均仍節省約132.103毫秒。誤差棒表示樣本標準差。各欄以原始值計算後分別四捨五入，合計與畫面上兩欄相加可能差0.001毫秒。

[逐回合紀錄](data/full/batch.csv) · [批次統計](data/summary/batch_summary.csv) · [單筆運算統計](data/summary/operations.csv) · [簽章取樣次數分布](data/figures/trials.png)

## 通訊成本

![逐筆與聚合封裝長度比較，100筆分別為230.4及210.1MB](data/figures/wire.png)

100筆逐筆封裝共230,414,800位元組，聚合後為210,138,412位元組。省下的20,276,388位元組來自99份標頭與回應向量。兩個公鑰矩陣仍須逐筆保留，因此資料量的降幅小於驗章時間的降幅。圖中1MB為1,000,000位元組。[原始長度](data/full/wire.csv)與[實測及論文估算對照](data/summary/bytes.csv)均可查閱。

## 原論文與實作差異

完整規模採用論文的n = 512、q = 2²⁵與k = 512，計算得m = 25,600。縮小規模供逐項驗算。部分私鑰與簽章的取樣參數、5秒時間窗、64位元組訊息及整數編碼均由本專題設定。

測量涵蓋同一台Apple M6電腦上的CPU運算。封裝長度另計，計時排除網路傳輸、集批等待及封包編解碼。這些結果只比較本機的兩條路徑，無法直接推算道路上的端到端延遲。[實作對照表](docs/IMPLEMENTATION.md)詳列10個演算法、參數依據與簡化範圍。

## 專案目錄

| 位置 | 內容 |
|---|---|
| [src/](src/) | C++20入口、格運算、金鑰、認證、封裝與計時 |
| [tests/](tests/) | 功能測試、NTL與GMP大整數核對、Python獨立驗證 |
| [tools/](tools/) | 選用函式庫建置、資料查核、統計與繪圖 |
| [data/](data/) | 公開測試樣本、原始CSV、統計表、執行紀錄、圖表與截圖 |
| [docs/](docs/) | 10頁報告、架構圖、驗章流程圖及四份操作與說明文件 |
| [Makefile](Makefile) · [run_demo.command](run_demo.command) · [SHA256SUMS](SHA256SUMS) | 編譯、快速示範及檔案校驗 |

## 個人貢獻、AI協助與參考來源

本人選定Zhu與Guan的論文，確定研究方向與比較範圍，要求釐清參數及簡化處，並確認實驗規劃與報告架構。OpenAI Codex協助整理文獻、撰寫C++與Python程式、測試與計時、核對數據、繪圖、編排報告及整理程式包。

格陷門與原像取樣參考[Micciancio與Peikert](https://doi.org/10.1007/978-3-642-29011-4_41)，拒絕取樣參考[Lyubashevsky](https://doi.org/10.1007/978-3-642-29011-4_43)。[貢獻與來源說明](docs/CONTRIBUTIONS.md)收錄報告的7筆文獻及第三方軟體來源。
