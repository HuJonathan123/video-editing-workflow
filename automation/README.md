## 2026-10-18 最新：Bilibili 改为《世界遗忘角落》

用户已将B站方向改为被遗忘的工程、废弃设施与地方谜团，首支Peter Dibble的Coalca Landing调查。立即停止旧韩综后续制作与重投，保留历史稿件。先按 `world-forgotten-workflow.md` 和 `world-forgotten-state.json` 制作短样片、封面及标题供用户核查；三项核查通过后已获授权直接完成整片上传。用户报告权益中心Lv2，投稿时核实原生合集控件并创建／复用《世界遗忘角落》。片尾保持此前画面，版本澄清见新状态。其他平台原流程不变。此条优先于下文全部旧B站方向。

## 2026-10-17 最新平台分流：Bilibili 改为韩综简体分集

此规则优先于下文所有旧的三平台同片要求。Bilibili 停止直播精华的新上传与历史补发，仅执行 `variety-workflow.md`：韩国 K-pop 明星综艺、每集20分钟、全简体中文字幕和画面文字翻译、片尾三连提示；香港时间每天07:00／12:00／17:00／21:00一次一集，当前来源发布完全部集数后才处理下一来源。YouTube Shorts／TikTok 保持原09:00／16:00直播精华流程，工具、双语字幕及风格要求不变。韩综不套用下文的竖屏、双语、配乐音效或旁白要求。

# 本機 Shorts 自動剪片

## 下一次剪輯起：新版面及音效配樂（2026-10-17 最新要求）

用戶已明確把音訊要求提前到**下一次新剪輯立即生效**，之後沿用，不再等 10 月 18 日。每輪必讀 `layout-style.md` 及 `audio-style.md`：一般片段用單一主畫面置中，在不影響內容下盡量放大；FIFA 砸手柄、Kai 受驚等需要同時呈現事件與反應時，允許事件區＋放大實況主的同步雙畫面；上下純白底，上方寫主題／前設，下方英／繁中字幕緊貼片段；hujohnclip_ 水印保持實際主畫面中央附近，不新增 logo。禁止重複模糊裝飾背景；反應雙畫面按 `layout-style.md` 的事件需要使用，不一律禁止。增加爆炸、fah 類反應音效，配合笑點／揭幕／轉折；配樂更明顯、減輕過度 ducking，保持人聲清楚並檢查整支混音。參考：https://www.youtube.com/shorts/kdbU15G3SCw 及用戶提供的頻道截圖。這些要求優先於下文舊版面、字幕位置及音訊生效日期；須在實際 renderer 落實及檢查輸出，不能只改文字計劃。每日兩輪及三平台工具維持最新決定。

## 2026-10-17 最新發布工具及已完成新片

TikTok 按用戶要求保持 Metricool，不再嘗試本機登入。YouTube／Bilibili 的 social-auto-upload 已完成真實公開發布驗證：全新 Kai 新車揭幕（31.24 秒、中英字幕）已同批在三平台公開，回執見 `outputs/kai-narrow-car-reveal-20261017/clip-01/upload-state.json`。YouTube `0Ay5K-hYuQY`、TikTok `7697322230396488974`、Bilibili `BV1pBJb6BE8H`；不重發。以下舊的登入／試用待辦以 workflow.md 最上方最新規則及實際狀態為準。

## social-auto-upload 設置與單輪試用

已安裝 `tools/social-auto-upload` 的獨立 Python 3.12 環境。雙擊 `設定三平台登入.command` 依序登入 YouTube、TikTok、Bilibili；密碼及驗證碼只在官方頁面／App 輸入，登入檔留在本機 cookies 資料夾。程式僅登入，不上傳。帳戶設置記錄於 `social-upload-setup-state.json`，尚未完成三平台登入或實際投稿驗證。用戶已澄清下一輪照常剪片，先經 Metricool 上傳 YouTube 和 TikTok；再下一輪才試用 social-auto-upload，不跳過任何製作輪次。次數追蹤見 `social-upload-trial.json`，詳細規則以 `workflow.md` 最上方為準。

## 2026-10-16 三平台目標（最新優先）

Bilibili 補發待處理：今日 09:00 Kai Outlast 已獲用戶指示補發，尚未實際上傳。需用戶手動在 Chrome 的 ChatGPT extension 開啟「允許存取檔案網址」後接續，詳細待辦及狀態見 workflow.md／bilibili-connection-state.json。

每輪同一成片發到 Bilibili、YouTube Shorts、TikTok，允許使用不同工具。YouTube／TikTok 沿用 Metricool；Bilibili 走 Chrome 網頁投稿，已登入 hujohnclip_（UID 3632309030881791）；認證及重新登入後，已確認影片上傳入口正常、先前實名限制消失。後續每輪用網頁投稿；尚未以實際 Bilibili 投稿驗證完整發布流程。三平台各自記錄回執與失敗狀態，只補未成功的平台。此設定覆蓋下文舊有兩平台描述；細節見 `workflow.md` 最上方三平台規則。

## 2026-10-15 新剪輯風格（最新優先）

每輪必讀 `editing-style.md`。兩平台名稱統一 `hujohnclip_`；成片全程加清晰水印。從較長事件中刪冗餘、做多段剪輯，保留鋪墊與完整高潮；按片段選背景音樂，在高潮卡重拍／做合適結尾效果，並重核雙語字幕。禁止仍把未剪的單段、無配樂草稿直接當作完成品；若原音內容確實不宜配樂，必須記錄理由。範例與具體欄位、檢查標準見 `editing-style.md`。

## 2026-10-15 最新流程（優先於以下舊有設定）

香港時間每天 09:00／16:00，按 `workflow.md` 選取 IShowSpeed、Kai Cenat、Jynxzi、Ray 最新直播的未用精彩事件，製作中英雙語精華，完成 agent 品質檢查後直接公開發布，不再逐片等待人工批准。每輪回顧最近 3–5 支成效並套用改善。發布前使用 `publication_history.py` 檢查、保留及記錄，允許同場直播不同事件，禁止重複歷史片段。YouTube 及 TikTok @hujohnclip_ 已連接；每天兩次直接跨平台發布；抖音按用戶要求稍後再提供連結。詳細流程及命令見 `workflow.md`。


目標：先 YouTube Shorts、英文、每月 HK$0–500；素材先產出可覆核的本機預覽。

影片放進 `inbox` 後，背景工作每 5 分鐘檢查一次。網址則用 `examples/youtube.source.json` 的格式存入 `inbox/*.source.json`。素材檔案需要穩定 60 秒才入佇列。睡眠或關機期間不執行，登入後恢復。

已實作：YouTube 英文字幕讀取、文字候選排序、僅下載候選及前後文、本機 Whisper 無字幕轉錄／譯英文、9:16 1080×1920 渲染、完整構圖加模糊背景（舊模式，下一支禁用，改依 `layout-style.md` 按事件選單／雙畫面白底）、英文字幕、可選原創解說配音、字幕閱讀速度檢查、檔案版本／SQLite 佇列／重跑去重、人工覆核及 Metricool 發布交接。

三個製作分工為 A 選片製作、B 標題包裝、C 發布交接。已依用戶選擇啟用每日 09:00／16:00 返回本聊天的 Codex 定時工作，使用現有帳戶用量並依序負責三個角色；本機背景程式處理固定影音步驟。冇新素材或仍等待同一項覆核時保持安靜，只報告新成片、重大失敗或新的必要行動。進度與通知去重保存於 `ai-state.json`。候選分數不能代表笑點理解或流量預測。

AI 定時工作需要電腦開機、app 保持運行，且工作區檔案可存取；本機五分鐘影音工作需要登入及電腦醒著。[官方定時工作說明](https://learn.chatgpt.com/docs/automations)。

## 新的選片與女聲設定

用戶於 2026-10-14 指出初版內容普通、片頭聲音機械。舊三支保留為對照，佇列標記 `superseded`，不再推薦發布。每日兩次工作已更新，先讀 `creative-guidelines.md`。

新來源預設先用 `comment_markers.py` 讀取最多 500 則頂層熱門評論，找匿名時間標記與附近的獨立觀眾／評論提及，再以完整事件決定是否採用。保留讚好未知值；同一評論重複時間只算一次，多時間清單的讚好分配權重。這些是評論訊號，不是觀看或留存熱點。無可用時間標記時要求人工選段，不能把文字關鍵字結果冒充觀眾熱門時段。

已讀取當前片源 500 則評論，其中 77 則有有效時間點；這是有上限的熱門排序樣本，不代表全部觀眾。來源 55 分鐘附近的合唱課有 9 位觀眾提及、相關評論合計 33 個讚好；1:39 附近互動有 4 位觀眾提及、相關評論 65 個讚好。最多提及的 1:33 段在抽樣前後文中未確認原因與完整收尾，先放棄。去識別證據在 `outputs/comment-timestamps.json`。

片頭預設本機 Kokoro `af_heart` 女聲，正常語速、約 2–3 秒短句，生成不需要網路或付費 API。它仍是合成聲音。模型缺失會報錯，不自動回退到 Samantha。[模型說明](https://huggingface.co/hexgrad/Kokoro-82M)、[本機執行器](https://github.com/thewh1teagle/kokoro-onnx)。

`plan.json` 可包含 `timeline` 以原時間順序縮短冗餘；字幕隨保留片段重新對時。`reaction_split` 是舊有帶模糊背景的上下雙畫面功能；需要放大實況主反應時允許雙畫面，但須依最新 `layout-style.md` 改成白底、合適分區及同步事件／反應，不能直接交付舊版面。不能重新排序來捏造一次不存在的反應。

用戶追加繁體中文字幕，交付預覽保留英文並燒錄中文：英文在上、中文在下，片頭字卡也有中文。每支片的 `captions.zh-Hant.json` 記錄成片相對秒數與翻譯，`plan.json` 設定 `subtitle_languages: ["en", "zh-Hant"]` 和 `hook_zh_Hant`；渲染後另存 `captions.zh-Hant.srt`。初步本機英文草稿須由 Codex 補中文後才交付。翻譯綁定英文逐字稿及剪輯時間，變動後需重新校正；不能把舊翻譯套到新切點。每日兩次工作沿用 `creative-guidelines.md` 中的最新雙語要求。

## 使用

在此工作區執行：

```sh
python3 automation/pipeline.py doctor
python3 automation/pipeline.py run --now
python3 automation/pipeline.py status
python3 automation/pipeline.py retry JOB_ID
python3 automation/launchd_control.py status
python3 automation/launchd_control.py uninstall
```

每個 job 在 `outputs/JOB_ID`：來源記錄、英文逐字稿、候選與製作交接。每支片在 `clip-01` 等資料夾：`preview.mp4`、英文 SRT／ASS、`poster.jpg`、剪輯 `plan.json`、包裝 `metadata.json`、`quality.json`、`review.json`。

修改 `plan.json` 的起訖秒、開場字卡 `hook`、原創英文解說 `commentary`，或修改 `transcript.en.json` 後，下一輪重新渲染；舊覆核失效。`fit` 保留完整構圖，`center_crop` 是明確選用的中心裁切。按 `editing-style.md` 刪去冗餘，逐片選擇音樂及卡點；新增全程水印、背景音樂壓低、短暫放大及收尾淡出支援。

原始字幕只提供句子時間；拆分長字幕使用近似比例時間，不宣稱逐字精準。多人講話、人名、罵語、画面梗及聲音需要看成片。Whisper small 首版用來控制本機資源，不承諾達到人工翻譯品質。

## 发布交接

先看完整成片並校正字幕、切點及標題。`metadata.json` 填入最終英文標題、描述、`made_for_kids` 布林值及未來帶時區的 `publish_at`。來源 `.json` 記錄實際使用依據及範圍：`owned`／`licensed`／`public_domain`／`reviewed_use`，附 `evidence`，明確列出商用及改編範圍。

```sh
python3 automation/pipeline.py approve /absolute/path/to/clip-01 --reviewer Jonathan
python3 automation/pipeline.py export /absolute/path/to/clip-01
```

匯出的 `publish-handoff.json` 交給已連接的 Metricool 工具，媒體上傳後建立排程，保存平台識別碼。上傳前核對工具接受的媒體附件／媒體識別碼；目前本機檔案尚未託管。官方 API 指南提醒排程媒體需準備有效、可存取且不過期的連結及媒體識別碼，不能直接把本機路徑或暫時網址當作已完成上傳。[Metricool 媒體說明](https://help.metricool.com/basic-guide-for-api-integration-r97af)。背景 Python 程式無法直接使用聊天內的 MCP 登入；目前沒有本機 Metricool API 憑證或媒體託管設定，因此它不會自行公開影片，亦未實作自動發布後 48 小時／7 日取數。使用範圍未知可先做本機草稿。

vidIQ 目前沒有已授權頻道；Metricool 連到 `UCbsxIbg9Y2h7BO1vcB3ZxUQ`，品牌 `7402647`，香港時區。付費服務預設關閉，沒有購買訂閱、使用付費 API 或消耗 vidIQ 額度。HK$500 是政策上限；本機程式目前沒有付費調用，所以不是費用量測報告。

## 安裝及驗證

此 Mac 已配置 FFmpeg、whisper.cpp、本機 small 模型、項目虛擬環境內的 yt-dlp。核心 worker 使用 Python 標準庫。若搬到另一台 Mac：先安裝 FFmpeg／whisper.cpp，下載官方 GGML small 模型到 `models`，建立 `.venv` 並安裝 `yt-dlp[default]`，最後安裝背景工作。

```sh
python3 -m unittest discover -s automation/tests -v
python3 automation/launchd_control.py install
```

上游說明：[whisper.cpp](https://github.com/ggml-org/whisper.cpp)、[yt-dlp](https://github.com/yt-dlp/yt-dlp)、[FFmpeg](https://ffmpeg.org/ffmpeg-filters.html)。YouTube 擷取會受網站變動影響；失敗記錄在 `logs`，不建立假的成功成片。下載器優先選可直接分段讀取的 HTTPS H.264，避免混用 HLS 時戳導致空影片。
