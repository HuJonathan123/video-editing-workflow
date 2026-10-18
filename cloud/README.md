# 剪片雲端基礎環境

環境名稱：`video-editing-base`；用途：安裝並驗證剪片工具及現有流程。

在雲端 Linux、Python 3.12 環境執行 `bash cloud/setup.sh`。基礎映像需提供 Node.js、FFmpeg/ffprobe、fontconfig、Noto CJK/Liberation 字型、GCC/G++、make、Git 及 Python venv；腳本不使用 sudo 或修改系統目錄。額外安裝 CMake、Whisper.cpp、Kokoro、yt-dlp、social-auto-upload 與 Chromium 到工作區。上傳器固定至目前本機版本，並套用現有 Bilibili 來源標示／YouTube 上傳完成檢查修改。模型下載後比對本機 SHA-256。渲染器在 Linux 使用 libx264；Mac 維持原預設。

讀取順序：`automation/config.json`、`automation/workflow.md`、`automation/layout-style.md`、`automation/audio-style.md`、`automation/world-forgotten-workflow.md`、兩項最新狀態及 `automation/publication-history.json`。文件內較新的明確規則優先。YouTube/TikTok 執行直播精華；Bilibili 已停止韓綜及直播精華，執行《世界遺忘角落》，原音16:9、人聲簡中在上英文在下、中央35%水印、中文化原封面＋EP、［中文字幕］標題及既有貓咪片尾。不要因為搬遷重投任何歷史影片。

## 雲端設定交接

環境安裝指令：`bash cloud/setup.sh`。每個新 shell 先 `source cloud/env.sh`，再執行 `bash cloud/check.sh`；此入口保留完整 `automation/.venv/bin/python cloud/smoke.py`，並額外檢查 Chromium 真正啟動、DOM 操作及關閉，任一失敗即回傳非零。工具 PATH、fontconfig、XDG cache 與 Chromium 路徑均在工作區，不依賴可寫的 HOME。沒有登入資料也可執行瀏覽器離線檢查。保存實際結果。需要 Node.js（yt-dlp JS runtime）。依安裝錯誤補齊依賴後重試；未通過不能宣稱就緒。

網路需存取：套件管理器、github.com、api.github.com、raw.githubusercontent.com、release-assets.githubusercontent.com、huggingface.co 及實際模型重定向主機；正式來源查詢需 youtube.com、www.youtube.com、youtu.be、i.ytimg.com、*.googlevideo.com；發布需 Bilibili／YouTube／Metricool 實際 API 及上傳主機。依雲端介面支援的網域格式設定及實測，不能僅靠這份清單宣稱下載／發布正常。

程式庫保留流程、程式、目前設定、學習與去重紀錄，以及已確認的2.1MB片尾。原始影片、歷史成片、模型、虛擬環境、SQLite、本機瀏覽器狀態及cookies不進Git。歷史及進行中檔案的絕對Mac路徑是來源紀錄，不能當作雲端可用路徑。依來源ID重新取得需要的素材；使用新的輸出資料夾，不覆寫已投稿版本。舊渲染腳本可能有Mac專用字型／路徑，僅作風格參考；正式長片使用已支援Linux的共用renderer。

## 正式切換條件

建立基礎環境不代表自動發布已搬好。本機仍有兩個ACTIVE heartbeat：Shorts每日09:00／16:00；Bilibili每日06:00／11:00／16:00／20:00準備，目標07:00／12:00／17:00／21:00公開，時區Asia/Hong_Kong。

1. 在雲端核實YouTube/Bilibili登入身分與TikTok所用Metricool連接。cookies與憑證需透過雲端安全機制另外供應；不能提交到Git或公共媒體主機，也不能把本機連接狀態當作雲端已登入。
2. 核實全部pending／unknown／submitting，尤其《世界遺忘角落》最近集數。切換前再同步最新publication-history及狀態，備份本機紀錄。此Git快照只是搬遷時間點的紀錄。
3. 選定唯一執行端，停止舊排程並驗證停止後，才啟用對應雲端排程。不得讓本機和雲端同時發布；兩端flock／JSON無法提供跨機鎖。
4. 用同一個持久雲端工作區執行連續輪次，或另建真正共享的交易型狀態儲存。新任務從環境快照建立，不能把基礎環境內的publication-history當跨任務共享資料庫。
5. 用實際素材試渲染、查重和讀取帳戶；只在有已授權新片且通過既有品質檢查後提交一次，保存平台ID、公開頁與回執。

未完成切換前，保持本機排程原狀，環境設定過程只做安裝和測試，不發布新片、不重試舊稿、不自動建立第二套排程。

官方環境行為：https://learn.chatgpt.com/docs/environments/cloud-environments

## 本次雲端實測（2026-10-19，香港時間）

無 sudo 工作區安裝已實際執行，Python 依賴與 CPU Whisper 編譯完成。19 項既有單元測試、Kokoro 合成與獨立雙語／片尾渲染曾通過；內容、品質、去重測試及模型雜湊未修改。介面儲存網域後重新測試，huggingface.co 仍回 CONNECT 403，cdn.playwright.dev 仍回 Domain forbidden 403，未改換來源。完整 smoke 因缺 ggml-small.bin 在 ASR 階段失敗；Chromium 啟動檢查因瀏覽器尚未下載而失敗。因此環境仍未就緒，需要平台網路設定實際套用／修復後重新安裝及執行兩項完整檢查。名稱與僅限本人存取由使用者在介面核實。
