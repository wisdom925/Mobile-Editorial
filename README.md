# Editorial Publisher 2.2

**繁體中文** · [English](README.en.md)

一份素材可以產出手機單檔 HTML、手機直式 PDF、電腦互動 HTML 和 A4 PDF。預設台灣正體中文。保留技能識別名稱 `mobile-editorial`、原安裝路徑、既有手機指令與檔名。

## 2.2 閱讀選項

打開 HTML，點右下角「閱讀選項」。手機與電腦共用同一組工具，不需要改原有的 mep、dep 或 aep 指令。

- 保留原始版型，隨時切換紙張、極簡、工程圖紙、金融、雜誌五種主題。明暗可跟隨系統或手動指定。字級 85% 至 160%，點百分比還原。
- 頁面頂端與按鈕顯示閱讀進度。點「畫重點」，在單一段落選字，再按「儲存標記」。點標記可移除。偏好與選取位置只儲存在本機瀏覽器，若停用儲存或改用其他裝置，設定可能無法保留。
- PNG 匯出目前篩選及展開的文章，不含工具列或私人標記。超長頁面或瀏覽器不支援時改用 PDF。列印套用原版型，保留完整內容，不受主題、字級、收合和篩選影響。若預覽器阻擋腳本，請改用完整瀏覽器。
- 新增章節編號與六種提示類別。詳見[編輯指南](references/editing.md)。所有互動元件均內嵌在輸出檔中。舊 HTML 需重新產生才能使用新功能。

## 2.1.1 字型修補

依 [Issue #2](https://github.com/wisdom925/Mobile-Editorial/issues/2) 的 macOS 實測，繁中黑體依序優先使用 Noto Sans CJK TC、Noto Sans TC、Heiti TC、PingFang TC。Chromium 跑 [Issue #1](https://github.com/wisdom925/Mobile-Editorial/issues/1) 原稿、對照標題和 technical 版時，首次輸出必須沒有錯誤與警告，且不能出現 `first_attempt`。另檢查所有非空白字元的頁面邊界。一般文章保留字型重試機制。

## 2.1 閱讀與驗收

針對 [Issue #1](https://github.com/wisdom925/Mobile-Editorial/issues/1) 加入[原始案例](assets/issue-1.json)與對照測試。手機三欄表會量測內容並在過密時改成逐筆比較，電腦保留寬表。詳見[編輯指南](references/editing.md)。來源標題和第一筆註記保持相鄰，長清單可分頁。

列印優先使用已安裝的 Noto 繁中字型。Chromium 偵測到 PDF 抽字或字形異常時，標題與引用區最多切換一次列印字型並重新驗證。翻閱 qa/report.json 的 errors、warnings、info 與 first_attempt。macOS 和 Linux 字型可能不同，請在實際輸出機器執行測試。

安裝後從專案根目錄執行以下命令。第一行測試指令重跑 Issue #1，第二行執行全部測試。WeasyPrint 為選配，缺少時會略過對應測試。

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/test_issue_1.py
"$PY" -m unittest discover -s scripts -p 'test_*.py' -v
```

## 快速使用

> 使用 mobile-editorial，以 aep 模式把這份資料製成手機與電腦報告，核對來源後交付四份檔案。

| 短碼 | 交付內容 |
|---|---|
| mep | 手機 HTML 和 100 × 178 mm PDF（預設） |
| dep | 電腦 HTML 和 A4 PDF，自動選版 |
| depx / depr | 主管決策 / 投資研究 |
| dept / depe | 工程技術 / 深度專題 |
| aep | 手機與電腦共四檔 |

短碼由 Agent 解讀，若未自動載入請加上技能名稱。電腦版含目錄、章節收合、表格篩選、排序與重設。操作需開啟 JavaScript，列印保留所有資料。手機寬表自動拆分，每段保留第一欄。電腦遇七欄以上預設整份橫印。詳見[電腦版編輯指南](references/desktop.md)與[虛構數據範例](assets/desktop-example.json)。

安裝後在原始專案執行以下命令。可用 `--orientation portrait` 或 `--orientation landscape` 指定紙張方向。報告位於 `build-all/qa/report.json`，從 editions.mobile 與 editions.desktop 讀取檔名，電腦驗收寬度為 1024、1280、1440 px。

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/publish.py assets/desktop-example.json --mode aep --out build-all
"$PY" scripts/test_editions.py
```

## 1.1 更新

檔名依主題及日期產生。HTML 與 PDF 共用檔名主體，程式在 `build/qa/report.json` 回報實際檔名。自動調整表格欄寬，PDF 加入頁碼。設定 `kind` 選版型，`palette` 可用 indigo 或 ink。以 [分組名單](references/editing.md) 保留原文姓名，驗證人數與角色。指定 `terms` 可檢查缺漏的原文專名，需先由 Agent 從來源核對清單。

沿用既有的鍵盤替代文字即可。載入技能後可搭配素材使用 mep（自動）、mepb（快報）、mepe（專題）、mept（技術）、mepm（雜誌）、mepi（投資）、mepj（日文）。短碼由 Agent 解讀。若平台無法自動載入，請明確指定 mobile-editorial。

**從舊版升級** 請依文末步驟備份舊目錄並重新安裝。只更新原始碼不會替換個人技能目錄。使用自動化程式時請改讀報告中的 html 與 pdf 欄位。

## 直接貼給 Agent

> 請從 https://github.com/wisdom925/Mobile-Editorial 安裝 mobile-editorial 到你自己的個人技能目錄。先讀 README.md 和 install.py，依你目前的身分選 claude、muse 或 hermes，在獨立環境執行安裝。保留現有不同版本。完成後用內附範例產生 HTML 和 PDF，回報安裝路徑、引擎、頁數、三種寬度的溢出結果及任何警告。若無法確認技能已載入，請明說。

## 手動安裝

適用 macOS 與 Linux。準備 Git、Python 3.11 或 3.12（含 venv 和 pip）、繁中文字型及可下載套件的網路。macOS 可用蘋方，Linux 建議 Noto CJK，精簡系統可能另需 Chromium 系統函式庫。

```sh
git clone https://github.com/wisdom925/Mobile-Editorial.git
cd Mobile-Editorial
python3 install.py claude
```

最後一行依使用的 Agent 選擇。安裝前可加 `--dry-run` 預覽路徑。

| Agent 官方文件 | 安裝指令 | 預設個人目錄 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `python3 install.py claude` | `~/.claude/skills/mobile-editorial` |
| [Meta Muse Code](https://dev.meta.ai/docs/muse-code/extending) | `python3 install.py muse` | `~/.agents/skills/mobile-editorial` |
| [Hermes Agent](https://hermesagent.com/docs/user-guide/features/skills) | `python3 install.py hermes` | `~/.hermes/skills/mobile-editorial` |

- 同一台電腦可用 `python3 install.py all`。Hermes 自訂設定檔請先指定對應的 `HERMES_HOME`。Muse Code 也可能讀取 Claude 的技能目錄，已能找到技能時可省略重複安裝。
- 安裝器在 `~/.local/share/mobile-editorial/venv` 建立共用的獨立環境，安裝依賴並下載 Chromium，範例成功後才複製技能。若已有瀏覽器，可先設定 `CHROMIUM_PATH` 為執行檔完整路徑，後續執行也要保留此設定。
- `--files-only` 只複製技能，略過套件、瀏覽器與測試，適用自行管理執行環境的使用者。其他相容 Agent 可將 [SKILL.md](SKILL.md) 與 agents、assets、references、scripts 一起放入名為 `mobile-editorial` 的目錄。

## 開始使用

開新對話確認 Agent 能找到技能。Claude Code 可輸入 `/mobile-editorial` 並附上素材。其他 Agent 可直接指定名稱。

> 用 mobile-editorial 將這串推文和附圖編成光通訊技術專題。給第一次接觸 CPO 的朋友看，保留規格和來源，分清楚作者推論和已確認事項。

可選 `editorial` 深度專題、`technical` 技術圖解、`brief` 研究快報、`magazine` 訪談。未指定時由 Agent 選擇。網址存取、圖片判讀與查證仰賴 Agent 本身的能力。遇到登入限制時可提供截圖或原文。分享前請確認圖片授權與個資。

## 驗收與維護

在專案根目錄執行，以下也可用來測試自訂的 [文章 JSON](assets/example.json)。[編輯指南](references/editing.md) 列出區塊格式和引用方式。

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/publish.py assets/example.json --out build
"$PY" scripts/test_publish.py
```

開啟報告中 html 和 pdf 欄位指向的成品（位於 build 目錄）。檢查 `build/qa/report.json` 的 errors、warnings、360／390／430 px 溢出值，以及同目錄的逐頁圖片。手動另存時紙張尺寸可能被系統改寫，分享時建議使用直接產生的 PDF。

只需網頁可加 `--html-only`。Chromium 無法啟動時可加 `--static` 使用 WeasyPrint 70.0（Linux 預設安裝，其他系統需另裝及準備 Pango）。此模式僅模擬手機排版。請實際檢查字型、分頁及圖片清晰度。

更新時先在原始專案執行 `git pull --ff-only`，將已安裝的舊目錄移至技能搜尋路徑外備份，再重跑安裝。移除時只需移走相應的技能目錄。所有 Agent 都停用後，才移除上述共用環境。

## 致謝

[Answer me with HTML](https://github.com/QingYunA/answer-me-with-html) 的主題切換、閱讀調整和文件導覽為本版提供設計靈感。此專案使用自己的閱讀介面、樣式與出版程式，沒有複製該專案的程式碼或素材。
