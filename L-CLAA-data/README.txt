L-CLAA｜補充實驗版數據與核對工具
陳駿瑋｜高等密碼學｜2026年12月29日

一、從這裡開始

完整解壓縮後開啟「數據核對.html」，可直接查看表6各組、表8公鑰差額、表9兩種封裝及原測60筆的敏感度。網頁由本機CSV產生，使用瀏覽器的原生展開功能，無須安裝軟體或登入私人儲存庫。

若要重算數據，請將終端機的工作目錄切換至本檔所在資料夾。以Python 3.9以上版本及標準函式庫執行下列指令。程式會核對檔案、公開樣本、原測與補測排程，逐表比對summary的統計結果。

    python3 recheck.py

最後一行應以PASS開頭。完整輸出另存於「核對結果.txt」。SHA256SUMS可用來發現檔案的意外變動，未經第三方簽章或時間戳認證。例行數據重算不必重新編譯，也不需要網路、帳號或秘密金鑰。

二、想查報告中的哪一項？

  第5章與第6章｜原程式各項參數在src/core.hpp，取樣表在src/trapdoor.hpp，通報、簽章及驗章在src/protocol.hpp，原格式在src/wire.hpp。data/test-small.log和data/test-full.log各有25項功能測試。data/example含原公開樣本，以及由同一份聚合樣本轉成的單矩陣封包batch-x.bin。
    python3 tests/verify_public.py --details
    python3 tests/verify_x.py
  前者核對3筆單簽、加總及8個座標。後者讀入單矩陣封包，重建另一個矩陣，逐位元組核對雙矩陣封包並檢查驗章等式。這個小樣本用於核對功能，不列入正式計時。

  第7.1至7.3、7.5至7.6節｜表5、圖4、圖5、表7與表8的原測資料在data/full。要查看每批100筆的30回合計時，請在data/full/batch.csv篩選count=100後按rep排序，或查看「核對結果.txt」中的「100筆配對時間」。原測於2026年12月26日完成，BASELINE.sha256列出10份原始紀錄。封裝的長度單位是位元組，時間單位是毫秒。
    python3 baseline.py
    python3 sensitivity.py
  第二個指令列出原測60筆第10回合的影響與100筆先後順序的分布。summary/baseline_leave_one_out.csv逐一暫略原測的每個回合。原測所有30回合仍用於正式結果，沒有剔除慢回合。

  第7.4節與表6｜詳見experiment/runs/primary/group-1至group-3。每組有setup.csv、keys.csv、single.csv、sets.csv、pairs.csv、wire.csv。每個系統在新的程序中產生公開矩陣與100組車輛金鑰。同一系統內，每輛車的10個序號共用其金鑰。每次的系統、公鑰集及10組承諾值均保存摘要。只憑摘要無法還原原始金鑰或逐筆重播當時的簽章。
    python3 summarize.py
  每次建置各有1,000筆簽章。每個序號包含100輛車各一筆的通報。車道與車速按車號和序號循環，每個序號共60種不同的64位元組內容。data/payloads.csv由相同的traffic函式列出所有位置的通報。三次建置重用訊息情境。

  第7.7節與表9｜wire.csv的XU沿用原格式，X只傳送X矩陣並於解碼時重建U。兩種格式均以32位元儲存公鑰元素。每次建置的10個序號各執行2個回合，每回合以兩種格式封裝相同的100筆，第二回合交換順序。因此，每種格式各有60筆觀測。兩種格式的individual_bytes欄均為原XU逐筆總長，請以bundle_bytes比較兩種聚合封裝。
  原論文以每筆一個矩陣、每元素25位元估算公鑰長度。先換成32位元，再換成實作的其他欄位，即為X的長度。最後按每筆一個32位元矩陣加回U，即為XU的長度。核對表8時以公鑰差額除以全部差額。核對表9的相對縮減時以雙矩陣聚合封包長度當分母，與表7的逐筆分母不同。

三、原始紀錄如何變成表格？

  pairs.csv每列以同一組簽章比較兩條路徑。count表示筆數，set表示訊息序號，round表示回合，block_position是該序號在10組中的執行位置，position是該筆數在6種批次中的位置。first_car是起始車號，車號到100後從1繼續。S-A代表先逐筆，A-S代表先聚合。第1至6回合和第7至12回合一一配對，同一車序、同一位置、相反的路徑順序。小於100筆時，起始車號輪換會改變所選車輛。暖機在正式計時前完成。
  逐筆驗章取sequential_ms。聚合總時間為路側檢查與加總的aggregate_ms，加上伺服器驗章的batch_verify_ms。先算未捨入的兩欄平均，再以兩者之差除以逐筆平均時間。wins為聚合較快的回合數，負降幅表示聚合較慢。主實驗不含聚集等待、封裝、通訊與解碼，wire.csv中的各時間也沒有加回主實驗。
  每種筆數共有360次配對。by_count.csv為全體結果，by_system.csv將每個系統的120次分開計算，by_set.csv將3個系統與10個序號組合成30列，每列各12次。表6範圍是這30個降幅的最小值至最大值，不是統計信賴區間。
  by_position.csv、by_order.csv與order_pairs.csv可查量測位置和先後順序。without_one_system.csv為暫略一整個系統後的比較。single_system.csv包含各系統單筆計時及取樣次數。by_format.csv、wire_system.csv、wire_set.csv依序呈現兩種編碼的全體、各系統、各序號結果。
  實驗計畫、執行時軟硬體紀錄及程式校驗值在experiment/protocol-plan.txt及experiment/meta。起迄時間用UTC表示。setup.csv及sets.csv的SHA-256摘要分別用來核查資料有無重複，實際抽樣與計時以原始碼為準。

四、重新執行C++測試或量測

原環境為Apple M6、16GB、macOS 27.2.1、Apple Clang 21.0.0，以C++20和-O3編譯，使用Accelerate與CommonCrypto。需安裝macOS命令列開發工具。原測與補測的程式碼分目錄保存，五個共用標頭檔已逐一比對。請使用尚不存在的結果目錄。新紀錄會有不同的亂數、金鑰、簽章與時間值。

  在本資料夾重新執行原測
    make
    ./lclaa test small
    ./lclaa test full
    ./lclaa bench full my-run

  選擇使用原測的大整數交叉檢查時，需要NTL及GMP。原測使用NTL 11.6.0與GMP 6.3.0。以下示範安裝於/opt/homebrew的情況。
    make lclaa-ntl PREFIX=/opt/homebrew
    ./lclaa-ntl test small
    ./lclaa-ntl test full

  重新執行三次補測，並在新資料夾重算所有表格
    cd experiment
    make study
    bash run-groups.sh new-results
    cd ..
    python3 summarize.py experiment/new-results --export new-tables
  每次先建置再依序做配對與封裝。所有正式計時均採完整規模。縮小試跑可用「./study small 1 example-run」，其輸出不能混入正式表格。軟硬體、程序排程、背景負載與隨機取樣次數都會改變計時，不應期待毫秒數相同。

  另行核對公開測試資料。下列兩個工具在主量測之外執行。請在本資料夾內為輸出檔取新名稱。
    clang++ -std=c++20 -O3 -Iexperiment/src tests/x_fixture.cpp -framework Accelerate -o fixture
    ./fixture new-x.bin
    cmp new-x.bin data/example/batch-x.bin
    clang++ -std=c++20 -O3 -Isrc tests/payloads.cpp -framework Accelerate -o payloads
    ./payloads > new-payloads.csv
    cmp new-payloads.csv data/payloads.csv

五、來源與使用範圍

主要依據為Zhu與Guan，IEEE Internet of Things Journal，2025，DOI 10.1109/JIOT.2025.3623886。原論文第IV節為協定依據，圖4、圖5與表IV、表V為效能比較來源。實作亦參考Micciancio與Peikert（DOI 10.1007/978-3-642-29011-4_41）及Lyubashevsky（DOI 10.1007/978-3-642-29011-4_43）。本資料包未附授權論文全文。
本資料包配合17頁自薦報告使用，主程式及測試取自課程專案v1.0.0。OpenAI Codex協助撰寫程式、執行實驗、統計核算及文件製作。個人工作與工具分工見報告聲明。模擬通報與公開測試樣本不含真實車主身分，資料包不含秘密金鑰。
