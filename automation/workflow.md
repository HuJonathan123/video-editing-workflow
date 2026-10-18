## 2026-10-18 最新：上方中英標題／介紹下移，緊貼主畫面

用戶指出上方中英文離主畫面太遠，且被短片平台頂部介面遮擋。**下一次及之後所有 YouTube Shorts／TikTok 新剪輯立即套用**。此項調整的是上方主題／前設／介紹，不是下方逐句字幕；下方既有緊密中英排版繼續保留。

- 上方英文及繁中視為一組，以**實際主畫面上緣**作底部錨點；雙畫面使用整個內容組的上緣。整組最下方可見文字底邊距主畫面約 **8–16px（1080×1920）**，不再放在頂部黑邊中央或固定 y=160／275。主畫面上緣為 y=456 時，整組文字的可見底邊應落在 y=440–448，文字向上排列；其他構圖按實際上緣重新計算。
- 英文在上、繁中在下，按實際可見字形排成緊湊組；主題和補充介紹都要一起下移，不能只移其中一行。不要靠增高主畫面前的空白或縮小主畫面解決。字多先精簡準確前設、按句意換行，再微調字級，不能把整組推回頂部介面區。
- 避開 YouTube Shorts／TikTok 頂部及右側介面，字幕不可壓住事件畫面。平台 UI 隨裝置／版本變化，不能宣稱一個固定安全框適用所有裝置。按實際平台預覽／可取得的介面覆蓋檢查，未有平台預覽須記錄限制；不得虛構通過。
- 下一輪須在實際 renderer 按內容矩形計算位置，不能只新增 plan 欄位或照抄本輪固定座標。導出後檢查開頭、標題／介紹變化及動態峰值，記錄上方文字可見 bounding box、內容矩形、實際 gap、平台覆蓋檢查方法及限制至 editorial-review.json。黑底、大字動態、較小繁中、下方字幕緊密間距及中央水印沿用。

## 2026-10-18 最新：Bilibili 改为《世界遗忘角落》

用户已将B站方向改为被遗忘的工程、废弃设施与地方谜团，首支Peter Dibble的Coalca Landing调查。立即停止旧韩综后续制作与重投，保留历史稿件。先按 `world-forgotten-workflow.md` 和 `world-forgotten-state.json` 制作短样片、封面及标题供用户核查；三项核查通过后已获授权直接完成整片上传。用户报告权益中心Lv2，投稿时核实原生合集控件并创建／复用《世界遗忘角落》。片尾保持此前画面，版本澄清见新状态。其他平台原流程不变。此条优先于下文全部旧B站方向。

## 2026-10-17 最新：Shorts／TikTok 黑底與誇張字幕

后续字幕间距补充：从下一次及之后新剪辑起，中文字幕上移贴紧英文最后一行，按实际可见字形保留约6–10px间距，并与英文同步弹跳；英文一行／两行均动态适配，不沿用旧修正版的大间距公式。黑底、夸张效果和较小中文继续保留。详见 layout-style.md 顶部最新规则；已发布影片保留。

目前修正版及之後新片依 layout-style.md 最上方規則：上下純黑底、英文粗體動態彈跳放大與重點詞變色、繁體中文較小。最新要求覆蓋下文舊的白底／弱動畫設定。Bilibili 韓綜保持畫面內簡體字幕、不加外框。

## 2026-10-17 最新平台分流：Bilibili 改为韩综简体分集

此规则优先于下文所有旧的三平台同片要求。Bilibili 停止直播精华的新上传与历史补发，仅执行 `variety-workflow.md`：韩国 K-pop 明星综艺、每集20分钟、全简体中文字幕和画面文字翻译、片尾三连提示；香港时间每天07:00／12:00／17:00／21:00一次一集，当前来源发布完全部集数后才处理下一来源。YouTube Shorts／TikTok 保持原09:00／16:00直播精华流程，工具、双语字幕及风格要求不变。韩综不套用下文的竖屏、双语、配乐音效或旁白要求。

# 每日兩次精華製作與直接發布

## 下一次剪輯起：新版面及音效配樂（2026-10-17 最新要求）

用戶已明確把音訊要求提前到**下一次新剪輯立即生效**，之後沿用，不再等 10 月 18 日。每輪必讀 `layout-style.md` 及 `audio-style.md`：一般片段用單一主畫面置中，在不影響內容下盡量放大；FIFA 砸手柄、Kai 受驚等需要同時呈現事件與反應時，允許事件區＋放大實況主的同步雙畫面；上下純白底，上方寫主題／前設，下方英／繁中字幕緊貼片段；hujohnclip_ 水印保持實際主畫面中央附近，不新增 logo。禁止重複模糊裝飾背景；反應雙畫面按 `layout-style.md` 的事件需要使用，不一律禁止。增加爆炸、fah 類反應音效，配合笑點／揭幕／轉折；配樂更明顯、減輕過度 ducking，保持人聲清楚並檢查整支混音。參考：https://www.youtube.com/shorts/kdbU15G3SCw 及用戶提供的頻道截圖。這些要求優先於下文舊版面、字幕位置及音訊生效日期；須在實際 renderer 落實及檢查輸出，不能只改文字計劃。每日兩輪及三平台工具維持最新決定。

## 2026-10-17 即時新片三平台發布完成

新事件 Kai 新車揭幕（Od9g7XfjiHg，publication key d8296bd3dde16dcc69c8）已同批在三平台公開，逐平台回執已核實。YouTube／Bilibili 實際使用 social-auto-upload，TikTok 實際使用 Metricool；此工具偏好沿用，TikTok 不再等待本機登入。成片及全部回執：`outputs/kai-narrow-car-reveal-20261017/clip-01/`。YouTube 0Ay5K-hYuQY（public且可播放）、TikTok 7697322230396488974（最終PUBLISHED）、Bilibili BV1pBJb6BE8H（state0、公開頁200、UID正確）。不得再上傳這個事件／區間。這是用戶即時要求的一次額外新片，原有09:00／16:00任務不取消、不重跑此事件。下文該輪試用／審核中狀態屬較早記錄，以上述回執為準；先前被拒的 Kai Outlast 特定檔案限制仍保留。

## 2026-10-17 用戶最新工具決定及即時新片

用戶要求停止 TikTok 本機登入嘗試，TikTok 保持使用原有 Metricool 發布。YouTube／Bilibili 試用已登入的 social-auto-upload；現在立即挑選未發布、未排程、未保留事件，製作一支新片並同批提交三平台。此項是即時手動製作，不取代原有每日兩輪。三平台同批指完成檢查後接續提交，平台處理／審核時間各異，須逐平台核實。這項工具偏好覆蓋下文原先三平台均使用 social-auto-upload 的計劃；不再因 TikTok 無本機登入而阻塞整批。

## 2026-10-17 TikTok 登入驗證待處理

TikTok 已進入電郵身份驗證，但用戶截圖顯示「已達嘗試次數上限，請重試。」目前無已保存 TikTok session；不可視為已完成登入或可使用 social-auto-upload 發布。保留既有登入視窗，禁止自動重發驗證碼／反覆登入；平台未提供確定解除時間。用戶完成官方驗證後再核對及保存。YouTube 及 Bilibili 設置不受此狀態影響。未經 social-auto-upload 提交的新 TikTok 影片，依原先規則可使用 Metricool 後備；已提交或結果不明者須先查重。

## 2026-10-17 Bilibili 本機登入及單平台試傳

2026-10-17 09:08 追蹤：指定 Speed 成片 BV1gcJ86XEyU 已由平台 API 核實 state=0、UID 3632309030881791，稿件管理顯示开放浏览；已更新同一 history key 為 published，不得重傳。下文該片審核中為舊狀態。

YouTube 本機登入已核對頻道 UCbsxIbg9Y2h7BO1vcB3ZxUQ，另已用 `sau youtube check --account hujohnclip_` 實測保存的會話可重用（valid）。上游 cookie_auth 已補正常繼續 YouTube Studio 相容性提示頁的處理，避免將該提示誤判成登入過期。TikTok 設置視窗已開啟，尚待用戶完成；依 social-upload-setup-state.json 的實際結果判定，未有 YouTube 新片試傳。

social-auto-upload 已核實登入 hujohnclip_／UID 3632309030881791，並按用戶先前要求提交指定的 Speed 對 Cole Palmer 成片（publication key 512249158958c7458dab）。已取得 BVID BV1gcJ86XEyU／aid 117451618519398，平台顯示審核中；已完成上傳及送審，尚未核實公開。不得重傳，後續只查同一 BVID。這是獨立的 Bilibili 單平台測試，不消耗後續三平台單輪試用；YouTube／TikTok 本機登入仍在設置。下文舊有登入未完成或所有 Bilibili 投稿皆受阻的描述不適用於此新片及已驗證的 CLI 流程；舊 Kai Outlast 被拒上傳的特定檔案限制保留。

## 2026-10-16 social-auto-upload 單輪試用（最新工具偏好）

用戶已澄清：下一輪照常選片、剪片及發布，先經 Metricool 上傳 YouTube Shorts 和 TikTok；不取消或跳過任何製作輪次。再下一輪才嘗試以 social-auto-upload 上傳三平台，現在先完成登入設置。這是單輪試用，不是永久取代現有工具。追蹤 `social-upload-trial.json`，下一輪新片完成 Metricool 提交並保存兩平台回執後，把 `metricool_new_clip_runs_before_trial` 由 1 改為 0；發布結果不明時先核實既有提交，不重發。核實既有排程、補發或登入設置不計一次新剪片。其後一輪才執行試用。試用後保存三平台結果並標記 consumed，不自動延長至往後所有輪次。

- 源碼固定於 `tools/social-auto-upload`，版本及環境見 `social-upload-trial.json`。本機入口 `設定三平台登入.command` 或 `tools/social-auto-upload/.venv/bin/python social-upload-setup.py PLATFORM`；設置程式只登入，沒有影片上傳功能。登入狀態見 `social-upload-setup-state.json`，未完成或過期不可視為已連接。
- YouTube／Bilibili 使用該環境的 `sau PLATFORM upload-video`；TikTok 尚未有 CLI，使用上游 `uploader.tk_uploader.main_chrome.TiktokVideo`，帳號檔為 `cookies/tiktok_hujohnclip_.json`。正式使用前讀當前實作及參數，檢查成片與 metadata；不要執行會遍歷 videos 資料夾的示例批次腳本。
- 三平台仍沿用同一 publication_history key、各平台 submitting／unknown／published 記錄及去重要求。工具返回成功不等於已公開；另取真正平台 ID、公開頁、發布狀態，保存原始回執。若例外發生在可能已提交之後，先標 unknown 查證，不可立即換工具重發。
- 試用輪開始時若某平台登入未準備好，只報該平台待設置；YouTube／TikTok 若確定完全未提交可沿用 Metricool，並明確標明該平台未完成 social-auto-upload 試用。Bilibili 未就緒保留待發。
- 本次設置及試用只針對未來新片；不以新工具補傳曾被上傳授權關卡拒絕的 Kai Outlast 檔案，也不清除下文既有阻塞記錄。該舊檔仍須遵守原授權關卡限制。
- YouTube 登入核對頻道 UCbsxIbg9Y2h7BO1vcB3ZxUQ；Bilibili 核對 UID 3632309030881791；TikTok 目前只保存登入狀態與用戶確認的帳戶名稱，正式提交前仍需核對登入身份，不能冒稱已自動驗證 handle。

## 2026-10-16 三平台發布（最新優先）

最新上傳阻塞（覆蓋以下舊恢復方案）：用戶已對具體影片及 Bilibili hujohnclip_ 投稿明確回覆「允許上傳並投稿」，但標準內建瀏覽器 setFiles 再次被 upload approval gate 拒絕，仍回報 user declined permission。影片未提交；不能重複要求相同聊天確認，也不能改介面／命令繞過拒絕。等待用戶親自在網頁選取影片上傳，或外部修復授權機制後再接續。用戶手動上傳完成後可接手填寫既有草稿及投稿，先檢查頁面和稿件避免重複。此時仍不能承諾後續 Bilibili 全自動發佈；兩個既有平台照常。

當前優先狀態：內建瀏覽器已登入並核對同一 UID；稿件管理仍為 0。實際 setFiles 上傳被授權關卡拒絕，工具回報 user declined permission，禁止改用其他介面或命令繞過。已在聊天再次要求這次具體檔案上傳的明確確認；等待新確認後只用標準選檔流程重試。影片仍未提交，Bilibili 的 failed 是授權前失敗，其餘平台已公開紀錄不變。詳見該片 bilibili-upload-state.json。

最新恢復方案：用戶已授予完整權限並要求完成補發。Chrome 原生選檔確認仍失敗；現改用內建瀏覽器（iab，browser 3／tab 1），避免修改 Chrome extension 設定。該瀏覽器為獨立登入狀態，已顯示新二維碼等待用戶確認。此時影片仍未提交；登入後按原有 key 659f693d6b5cde1f51dd 查重並補發，只在實際取得回執後更新狀態。Chrome 的設定頁封鎖仍有效，不得另用原生 UI、命令或檔案修改繞過。

最新補發要求與工具狀態：用戶明確要求現在補發今日 09:00 的 Kai Outlast 成片到 Bilibili，既有 publication_history key 為 659f693d6b5cde1f51dd，YouTube／TikTok 已公開，只補 Bilibili。稿件管理已查無任何稿件，影片尚未上傳。擴充功能上傳要求先由用戶手動開啟 ChatGPT extension 的「允許存取檔案網址」；原生選檔未成功，瀏覽器安全政策拒絕操作 chrome:// 設定頁並禁止繞過。不得自行另用其他介面更改該設定。待用戶確認設定後先再查重，使用同一 key 重試。投稿草稿及失敗原因已存於該片 bilibili-post-request.json／bilibili-upload-state.json。後續新片仍以三平台同批為目標，Bilibili 未解決時保留待發，其餘兩邊照常。

最新狀態：用戶完成認證並重新掃碼登入後，已再次核對 hujohnclip_／UID 3632309030881791（個人空間顯示「我自己」）。Bilibili 投稿頁已正常顯示上傳區和檔案選擇按鈕，先前實名限制已消失。下一輪正常製作時使用 Chrome 投稿 Bilibili，另兩平台沿用 Metricool。這只驗證了帳戶及投稿入口，尚未實際提交 Bilibili 影片或驗證公開發布；必須按實際回執報告。詳見 bilibili-connection-state.json。

用戶要求每輪同一成片發到 Bilibili、YouTube Shorts、TikTok，允許不同工具。此節取代下文所有僅發兩平台的目標；原有 09:00／16:00、剪輯風格、品質檢查和去重要求沿用。

- YouTube Shorts／TikTok 沿用已連接的 Metricool 品牌 7402647。Bilibili 使用已登入的 Chrome 網頁投稿；目前沒有可用的 Bilibili 專用發佈連接器，不假設 Metricool 支援 Bilibili。
- Bilibili 帳戶為 hujohnclip_（UID 3632309030881791），已完成登入及投稿入口檢查。每輪發布前仍核對登入身份及可見限制；若會話失效則保留該平台待發，只在需要時要求重新登入。用戶的手機／證件等資料留在官方流程，不收集至本機。
- 同時發布指同一製作批次分別提交三平台；上傳和審核耗時各異，不承諾同一秒公開。不新增付費工具或訂閱。
- Bilibili 發布前核對當前表單，準備平台適用的標題、簡介、分區、標籤、封面與來源署名；來源分類按實際情況填寫。使用同一已檢查成片，不為接平台重新剪輯。不要將送審、媒體上傳成功或草稿當作公開成功。
- 去重以同一 publication_history key 管理三平台。新增 Bilibili 到既有成片時，使用既有 key，僅補該平台；不建立重複素材 reservation。Bilibili 外部提交前先 record KEY bilibili --status submitting，保存 bvid／aid、投稿結果及審核狀態至該成片 bilibili-upload-state.json。送審期間保持 submitting 並記錄原始狀態；結果不明記 unknown，先查稿件管理後才能重試。只有核實公開頁與平台 ID 才記 published 及公開網址。
- 某平台未登入、失敗或待審時，其餘平台照常；保留該平台待發／待核實項目並報告真實狀態，不能將整批標成三平台成功。補發只補缺少的平台，不重發已成功的影片。
- 此設定適用後續每輪；不因新增平台自動補發全部歷史影片，也不重跑 2026-10-16 09:00 的既有排程。用戶明確指定歷史影片時再按同一 key 補發 Bilibili。
- 每輪回顧按平台分開保存數據；Bilibili 僅使用實際可取得的稿件數據，缺失保持未知。

## 單次排程例外（2026-10-16 09:00 香港時間）

用戶已將認可的 Kai Outlast 成片改為 2026-10-16 09:00 由 Metricool 排程同步發布到 YouTube／TikTok。跳過這一次原定早上自動選片、剪片及新發布，不補跑；09:00 任務即使延遲啟動亦適用。只核實既有排程回執，不能重發。2026-10-16 16:00 與其後每日兩輪照常。查 `outputs/kai-outlast-style-approved-20261015/clip-01/upload-state.json` 及 `ai-state.json`。

## 已獲用戶認可的正式風格範本（2026-10-15）

用戶已明確讚好 Kai Outlast 16.3 秒成片，要求立即發布並之後沿用。基準影片：`outputs/kai-outlast-style-approved-20261015/clip-01/preview.mp4`；可重現剪輯：`previews/2026-10-15-new-highlight/render_highlight.py`、`make_music.py`。每輪按此質感製作：實際畫面中央附近 35% 半透明 hujohnclip_ 水印；大字英／繁中字幕、短語彈出及少量重點色（下一支起字幕位置及白底樣式以 `layout-style.md` 為準）；從長素材刪冗餘；高潮配樂卡點、短震動放大、反應特寫和定格收尾。按新事件節奏調整，不固定所有片長／音樂／切點，也不能為模仿而重發同事件。這是用戶風格偏好證據，尚不是觀看／留存成效證據。

## 用戶追加修正：畫面內水印與誇張風格

水印必須疊在實際影片畫面內、中央附近，預設 x=50%、y=50%、不透明度 35%（半透明）。不得放在黑邊、空白標題區或影片框外。逐片避開主要人臉／關鍵物件，並檢查實際合成結果。字幕及高潮效果要更接近參考：大字、粗黑描邊、短語彈出、重點字換色、局部放大及短震動／衝擊效果；此為舊版面記錄；下一支起改依 `layout-style.md` 在上方白底放主題、下方白底放緊貼片段的字幕。仍保留英／繁中字幕及真實敘事。用戶這輪要求挑新的未用精華，不可再重剪同一個入球事件。

## 2026-10-15 新剪輯風格（最新優先）

每輪必讀 `editing-style.md`。兩平台名稱統一 `hujohnclip_`；成片全程加清晰水印。從較長事件中刪冗餘、做多段剪輯，保留鋪墊與完整高潮；按片段選背景音樂，在高潮卡重拍／做合適結尾效果，並重核雙語字幕。禁止仍把未剪的單段、無配樂草稿直接當作完成品；若原音內容確實不宜配樂，必須記錄理由。範例與具體欄位、檢查標準見 `editing-style.md`。

2026-10-15 用戶授權更新；本文件的排程、來源及直接發布要求取代舊有「每小時、僅提交素材、先人工批准」流程。

- 香港時間每天 09:00、16:00 啟動一次。本機製作耗時，發布在完成品質檢查後進行，不保證於整點完成。
- 每輪預設一支新的精華，跨平台使用同一成片。名單：IShowSpeed、Kai Cenat、Jynxzi，以及用戶追加、經常與 Kai Cenat 同台的 Ray。解析並驗證官方頻道／直播存檔身份後保存 ID，不把粉絲搬運頻道當官方來源；Ray 可採本人直播或 Kai 中有他的事件。
- 優先查看最近已結束的直播。可以再用同一直播的其他事件；不能重用任何歷史已發布、排程或結果未明的事件或素材時間範圍，包括先前兩支 Speed 精華。最新直播沒有可用評論時，檢查另一個來源或較早存檔。
- 先按熱門評論時間點、獨立觀眾提及及分配後的讚好尋找候選，再檢查畫面、原音和前後文。保留完整事件及收尾。抽樣上限 500；匿名記錄證據，不把評論訊號當留存數據。無可確認精彩事件時可以跳過本輪，說明原因，不能為湊數重發。
- 英文及繁體中文字幕一同燒錄；英文在上、中文在下。字幕和剪輯保持同步，核對人物、俚語、字型、閱讀速度及遮擋。保留事件畫面、反應及來源署名。適用時使用既有 Kokoro af_heart 短女聲片頭，不能壓過關鍵原音。
- 用戶已授權成片在 YouTube／TikTok 直接公開發布，無須每片再問人工批准。agent 仍須自行檢查完整成片、原音、字幕、標題、最新渲染及技術品質，記錄真實 agent 檢查，不能偽造 human_review 或來源授權。既有 source rights 保持真實；用戶發布授權與原作者授權是不同記錄。
- 已連接 Metricool 品牌 7402647、YouTube UCbsxIbg9Y2h7BO1vcB3ZxUQ。每次確認實際可用平台。TikTok @hujohnclip_ 已於 2026-10-15 連接；每輪直接公開發布到兩平台。連接失效時僅保留該平台待發布項目，另一平台照常執行。中國抖音與 TikTok 分開，用戶說稍後提供抖音連結，暫不催問或啟用抖音。
- 媒體託管沿用已成功上傳兩支片的方法；先讀 upload-state.json、現有發佈工具結構及既有記錄，不猜測本機路徑是遠端媒體網址。禁止使用會扣 vidIQ credits 的工具，0 credit 媒體工具可用。不新增訂閱／付費服務，每月原有 HK$0–500 限制保留。

## 去重與失敗恢復

先執行 `python3 automation/publication_history.py sync`，讀歷史記錄。候選原始來源时间與事件也在下載前核對。完成成片後：

1. `check CLIP_FOLDER --event STABLE_EVENT_LABEL`，時間有交集、同事件改剪或相同影片雜湊會拒絕。換標題、字幕、裁切不能令同事件變成新內容。另作語義比對，檢查同事件在另一位主播直播中的重複視角。
2. 發布前 `reserve CLIP_FOLDER --event STABLE_EVENT_LABEL`；取得 key 後保存於本輪記錄。
3. 每个平台外部提交前先 `record KEY PLATFORM --status submitting`。工具逾時／結果未明則標 `unknown`，先查平台和排程，不能盲目再次上傳。
4. 取得平台 ID 後 `record KEY PLATFORM --status published|scheduled --id ID --url URL --publish-at ISO_TIME`，並保存完整 upload-state.json 回執。上傳到媒體庫不等於公開發布；公開狀態須另外查證。
5. YouTube 成功而 TikTok 失敗／未連接時，只補 TikTok；不要重發 YouTube。`release KEY` 僅能在尚無平台提交或所有平台明確失敗時使用。reserved 記錄即使跨輪也不能自動過期，先核對其原因。

2026-10-15 TikTok 實際發布已驗證：Metricool `createScheduledPost` 的 `info` 為 JSON 貼文，`providers` 僅含 `tiktok`，`text` 為完整說明，`tiktokData.title` 必須另填；`privacyOption` 為 `PUBLIC_TO_EVERYONE`，`autoPublish: true`、`draft: false`。已託管影片網址放進 `info.media`；不要把 HTTPS 網址放進 `mediaFiles`，該附件參數會當本機檔案讀取。日期填香港帶時區的未來時間，貼文內 `publicationDate` 同時記錄 `dateTime` 及 `Asia/Hong_Kong`。前兩支已托管到 static.metricool.com 的 MP4 可直接重用。UI 也支援 Add video → From URL → Publish now。

必須取得 `providers[].status == PUBLISHED`、平台 video ID 及 publicUrl 才報告公開成功；PENDING／PUBLISHING 只表示已提交，不能重發。pending 的 Metricool post ID 存進 `tiktok-upload-state.json`，待真實 TikTok video ID 返回後再更新 publication-history 的 published 回執，不能把排程器 ID 當影片 ID。

## 每輪成效回饋

- 製作前讀最近 3–5 支的 YouTube／TikTok 可用數據：觀看、讚好、留言、分享、平均觀看時長、完播／留存（平台確有提供才使用）；附平台、發布經過時間、查詢時間和缺失項。歷史排程狀態須再次核實。
- 優先使用已連接 Metricool 的非 deprecated 分析指標；YouTube 可用 videos published in range，TikTok 用 posts。空 rows 是數據未同步／未返回，不能填成零；缺失、權限不足與未連接分開記錄。必要時使用已登入平台原生分析頁。
- 保存每輪原始回應與逐片快照到 `automation/analytics/`。比較相似片長、主題及相同發布年齡，積累 24h／48h／7d 觀察；不能把 6 小時和 3 天累積觀看直接比輸贏。比較樣本不足時標「觀察中」，不要推論原因已證實。
- 分析受歡迎內容的開場、衝突、反轉、表情、片長、字幕及題材。較弱內容檢查前段拖延、上下文不足、收尾、構圖、字幕負担。若有留存時間點再定位流失，不能從觀看量捏造留存。
- 在 `automation/learning.json` 記錄證據、成功／失敗假說、本輪採用的具體剪輯改進、下一輪一項主要實驗及效果是否待驗證。剪輯 brief 必須引用已採用改進，使反思真正改變成片。
- 每輪於本聊天簡短顯示最近數據、成效判斷、這次套用的改善，以及新片連結或跳過／失敗原因；不要只做分析而忘記剪片。數據豐富時按 Canvas 技能呈現一個簡潔回顧，聊天摘要保持簡短。
