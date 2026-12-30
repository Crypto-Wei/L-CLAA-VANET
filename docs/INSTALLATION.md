[專題首頁](../README.md) · [驗證指南](VERIFICATION.md) · [實作對照](IMPLEMENTATION.md)

# 安裝與編譯

從GitHub下載整個專案或用Git複製後，進入含有`README.md`、`Makefile`及`L-CLAA-data/`的根目錄。若單獨取得[補測ZIP](L-CLAA-data.zip)，請改用[資料包指南](../L-CLAA-data/README.txt)。

| 目的 | 需要的環境 | 第一個指令 |
|---|---|---|
| 核對報告數字及公開樣本 | Python 3.9以上標準函式庫 | `python3 tools/verify_results.py --all` |
| 測試、計時或執行快速示範 | macOS、Xcode Command Line Tools，示範另用系統Python 3 | `make` |
| 重現報告圖3的大整數驗證 | C++環境、NTL 11.6.0、GMP 6.3.0 | 請依下方安裝位置選擇建置方式 |
| 重畫報告及補充圖表 | Python 3.12、Matplotlib 3.10.9、NumPy 2.5.5、繁中字型 | `python3.12 -m venv .venv` |

## 1. 先檢查交付檔案

```sh
python3 --version
python3 tools/verify_results.py --all
```

這一步使用Python標準函式庫，會比對ZIP及展開後的檔案，重算原測與補測，並保留原始紀錄。如只想比對檔案，在macOS也可以執行`shasum -a 256 -c SHA256SUMS`。`python3 tools/verify_results.py`只重算原測。補測包也可單獨執行`python3 L-CLAA-data/recheck.py`。

## 2. 編譯C++程式

報告的量測環境為Apple M6、16GB記憶體、macOS 27.2.1與Apple Clang 21.0.0。主程式採C++20及`-O3`，使用Apple Accelerate、CommonCrypto和系統亂數來源。這份[Makefile](../Makefile)以macOS為目標，未在Linux或Windows驗證C++建置。

```sh
xcode-select -p
clang++ --version
make --version
```

若找不到開發工具，先執行`xcode-select --install`並完成系統安裝，再回到專案目錄。

```sh
make
make check
make check-full
```

`make`產生`lclaa`。後兩個目標分別執行`./lclaa test small`及`./lclaa test full`。完整規模需數GB可用記憶體，建立系統參數時會暫時沒有輸出。快速示範可直接執行`./run_demo.command`。若解壓工具沒有保留執行權限，可改用`zsh run_demo.command`。

### 編譯補測程式

在專案根目錄執行下列指令。最後一行以縮小規模測試配對程序與封裝流程，輸出目錄必須是新名稱。重做完整的三組量測請見[驗證指南](VERIFICATION.md)。

```sh
cd L-CLAA-data/experiment
make study
./study small 1 example-run
```

## 3. 選用大整數核對

選擇以下一種建置方式即可。標準功能測試與效能實驗不依賴NTL或GMP。

### 已有函式庫

如果NTL和GMP都裝在`/opt/homebrew`，其下包含`include/`與`lib/`，執行下列指令。

```sh
make -B lclaa-ntl PREFIX=/opt/homebrew
```

若兩者安裝在不同位置，分別指定安裝根目錄。以下為Homebrew分開安裝時的範例。

```sh
make -B lclaa-ntl NTL_PREFIX="$(brew --prefix ntl)" GMP_PREFIX="$(brew --prefix gmp)"
```

### 由官方原始碼建置

專案附有[建置腳本](../tools/build_reference.sh)，使用Bash、Python 3、Perl、make、tar及shasum。已有函式庫時可直接使用上一節的指令。

首次建置可讓腳本透過curl從官方站點下載兩份壓縮檔。

```sh
bash tools/build_reference.sh
```

離線建置時，將[GMP 6.3.0](https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.xz)與[NTL 11.6.0](https://libntl.org/ntl-11.6.0.tar.gz)的原始壓縮檔放在同一個目錄。保留檔名`gmp-6.3.0.tar.xz`及`ntl-11.6.0.tar.gz`。例如，兩檔都在下載資料夾時可執行下列指令。

```sh
bash tools/build_reference.sh "$HOME/Downloads"
```

兩種方式都先核對SHA-256，再於暫存目錄解壓與建置，將標頭及靜態函式庫複製到專案的`.reference/local/`，最後編譯`lclaa-ntl`。腳本不覆寫已有的`.reference/`。若函式庫已安裝完成，重新編譯時使用`make -B lclaa-ntl PREFIX=.reference/local`即可。若前次建置中斷，請保留紀錄，另在新解壓的副本重試。

### 驗證建置結果

```sh
./lclaa-ntl test small
./lclaa-ntl test full
```

兩次均應有`25/25 passed`，並顯示每個矩陣的抽核數與驗章等式的座標數。若需檢查記憶體存取與未定義行為，可另建置檢測版本。此版本不供正式計時。

```sh
make lclaa-san
./lclaa-san test small
```

## 4. 選用繪圖環境

[套件清單](../tools/requirements.txt)僅供繪圖使用。下列步驟將套件安裝在專案內的虛擬環境。首次透過pip安裝時需要可用的套件來源。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements.txt
.venv/bin/python tools/plot.py data/full recomputed
.venv/bin/python tools/draw_diagrams.py
```

| 輸出位置 | 內容 |
|---|---|
| `recomputed/summary/` | 由原始CSV重算的4份統計表 |
| `recomputed/figures/` | `batch.png`、`wire.png`、`trials.png` |
| `recomputed/images/` | `architecture.png`、`verification.png` |

中文優先使用標楷體，英文及數字優先使用Times New Roman。若本機沒有相同字型，程式會搜尋可用的替代字型。也可以設定環境變數`KAI_FONT`與`TNR_FONT`，值為本機合法安裝的字型檔完整路徑，再重新執行兩個繪圖指令。字型不同可能改變字寬與圖檔雜湊值。程式包已包含報告使用的成品圖，不含字型檔。

## 5. 常見問題

| 顯示訊息或現象 | 處理方式 |
|---|---|
| `SHA-256 mismatch` | 查看訊息指向的檔案。要核對原始交付版本，請在新解壓的副本執行。 |
| `NTL/ZZ.h`或`gmp.h`找不到 | 檢查各安裝根目錄下的`include/`與`lib/`，更新路徑後用`make -B`重建。 |
| `choose a new directory to protect previous results` | 原目錄已有量測結果，改用新名稱，例如`my-run-2`。 |
| 圖中文字缺字 | 確認本機字型涵蓋繁體中文，指定`KAI_FONT`後重畫。 |
| 只看到25項測試，沒有大整數核對 | 確認執行檔名稱為`lclaa-ntl`。一般版`lclaa`不會列出選用工具的結果。 |

接著依[驗證指南](VERIFICATION.md)核對測試輸入、預期輸出與報告頁面。
