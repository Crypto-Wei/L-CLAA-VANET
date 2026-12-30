[專題首頁](../README.md) · [技術報告](Final_Report.pdf) · [實作對照](IMPLEMENTATION.md)

# 個人貢獻、AI協助與引用來源

[技術報告](Final_Report.pdf)內頁第15頁概述個人工作及AI協助。本頁詳列分工、工具用途與對應檔案。

## 個人貢獻

我選定Zhu與Guan的L-CLAA論文，決定先完成程式並驗證正確性，再撰寫報告。我要求逐項核對原論文，說明沿用的參數、自訂數值與簡化的做法。審閱展示內容後，我要求補充實驗說明並比較量測結果與文獻數據。複審後，我採納補測建議，要求先完成實驗，再依結果修訂報告。

## AI協助範圍

本專題使用OpenAI Codex協助以下工作。

| 工作 | 協助內容 | 可查核成果 |
|---|---|---|
| 文獻與研究方法 | 整理主論文、相關研究及參數來源，對照演算法和程式，設計量測順序 | [技術報告](Final_Report.pdf)內頁第5–8頁、[實作對照](IMPLEMENTATION.md) |
| 程式與測試 | 撰寫C++與Python程式，建立功能測試、公開樣本驗證、大整數核對及兩種封裝格式 | [原始碼](../src/) · [測試程式](../tests/) |
| 實驗與結果 | 執行編譯、測試及計時，核對CSV、統計值與封裝長度 | [原始資料](../data/full/) · [統計表](../data/summary/) · [測試紀錄](../data/test-full.log) |
| 補測與重算 | 編排三組系統的配對及封裝量測，執行補測，重算統計表與製作離線查核工具 | [量測計畫](../L-CLAA-data/experiment/protocol-plan.txt) · [實作](../L-CLAA-data/experiment/src/) · [原始資料](../L-CLAA-data/experiment/runs/primary/) · [核對結果](../L-CLAA-data/核對結果.txt) |
| 圖表與報告 | 繪製角色及驗章流程圖、產生實驗圖表、撰寫中英文摘要與正文、修訂文稿及編排版面 | [說明圖](images/) · [量測圖](../data/figures/) · [報告](Final_Report.pdf) |
| 程式包 | 整理首頁、說明文件與建置工具，同步定稿及補測包，加入整合查核指令，測試解壓結果及檔案校驗 | [工具](../tools/) · [驗證指南](VERIFICATION.md) · [校驗清單](../SHA256SUMS) |

## 論文與技術來源

編號與報告相同。[1]為本次實作的主要依據，[2]與[3]用於相關研究比較，[4]與[5]分別支援格陷門與拒絕取樣的實作說明，[6]與[7]為繪圖工具的文獻。

1. D. Zhu and Y. Guan, [Lattice-Based Certificateless Aggregate Authentication Scheme With Conditional Privacy-Preserving for VANET](https://doi.org/10.1109/JIOT.2025.3623886), *IEEE Internet of Things Journal*, 12(24), 55486–55501, 2025.
2. J. Cui, J. Zhang, H. Zhong, R. Shi, and Y. Xu, [An efficient certificateless aggregate signature without pairings for vehicular ad hoc networks](https://doi.org/10.1016/j.ins.2018.03.060), *Information Sciences*, 451–452, 1–15, 2018.
3. L. Li et al., [Lattice-Based Conditional Privacy-Preserving Batch Authentication Protocol for Fog-Assisted Vehicular Ad Hoc Networks](https://doi.org/10.1109/TIFS.2024.3477305), *IEEE Transactions on Information Forensics and Security*, 19, 9629–9642, 2024.
4. D. Micciancio and C. Peikert, [Trapdoors for Lattices: Simpler, Tighter, Faster, Smaller](https://doi.org/10.1007/978-3-642-29011-4_41), *EUROCRYPT 2012*, LNCS 7237, 700–718, 2012. [作者公開的擴充版](https://web.eecs.umich.edu/~cpeikert/pubs/efftrap.pdf)收錄SampleD演算法。
5. V. Lyubashevsky, [Lattice Signatures without Trapdoors](https://doi.org/10.1007/978-3-642-29011-4_43), *EUROCRYPT 2012*, LNCS 7237, 738–755, 2012.
6. C. R. Harris et al., [Array programming with NumPy](https://doi.org/10.1038/s41586-020-2649-2), *Nature*, 585, 357–362, 2020.
7. J. D. Hunter, [Matplotlib: A 2D Graphics Environment](https://doi.org/10.1109/MCSE.2007.55), *Computing in Science & Engineering*, 9(3), 90–95, 2007.

## 軟體與資料來源

| 名稱 | 版本或使用環境 | 專題用途 |
|---|---|---|
| [Apple Accelerate](https://developer.apple.com/documentation/accelerate) | macOS 27.2.1 | 矩陣運算與分解 |
| [Apple CommonCrypto](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man3/CC_SHA256.3cc.html) | macOS 27.2.1 | SHA-256與SHA-512 |
| [NTL](https://libntl.org/)及[GMP](https://gmplib.org/) | 11.6.0及6.3.0 | 選用的大整數核對 |
| [Python](https://www.python.org/) | 報告使用3.12 | 獨立驗證、統計重算及繪圖 |
| [NumPy](https://numpy.org/citing-numpy/)及[Matplotlib](https://matplotlib.org/stable/project/citing.html) | 2.5.5及3.10.9 | 量測圖與架構示意圖 |

定稿內頁第16頁列出7筆參考文獻，軟體版本與用途見第5.1節和上表。架構圖與驗章流程圖依文獻[1]所述的角色及程序重新繪製。量測圖取自[本專題的CSV](../data/full/)，[終端機截圖](../data/screens/)為實際執行結果。程式包不附第三方論文全文、函式庫原始碼、字型或編譯後的執行檔。

[公開樣本](../data/example/)只保存小型公開矩陣及已簽署的合成通報與聚合封包。[補測紀錄](../L-CLAA-data/experiment/runs/primary/)的keys.csv記錄車輛序號、各階段耗時及通過旗標，另有系統與公鑰集合的摘要。車輛身分、註冊憑證及私鑰在本機測試時產生，無須使用真實帳號、密碼或API金鑰。實驗結果用於說明程式行為與單機效能。形式化安全性主張的來源與適用條件另見報告第6.3節。
