# 減字拼字台 · Jianzi Workbench

![A qin with a stopped note on string 5, and the jianzi composed for it](jianzi-notation-card.png)

[中文](#中文) · [English](#english)

## 中文

按部件拼合古琴減字的網頁小工具，附一個特例：把《碣石調幽蘭》唐寫本的文字譜逐句轉寫成減字。全部內容都在一個 `index.html` 裏（字型、資料、授權全文皆已內嵌），可直接放到 Neocities 或 GitHub Pages。

### 兩個部分

- 減字拼字台（打開即見）。在琴面上點弦與徽位，選左手指、右手指法、綽注急，即得減字字形、釋文、音高（依徽位弦長比例計算）與試聽；可排成竪行譜列，整串輸入碼可複製。網址加 `?code=s7.6k5` 可直接打開某一個字。
- 特例：《碣石調幽蘭》文字譜轉寫減字（拼字台上方的連結，或在網址後加 `#youlan`）。46 句逐句對照：左為文字譜原文，右為減字；點字看今讀、原文出處、唐譜原釋（彥根城博物館藏《琴用指法》陳仲儒部分、汪孟舒《烏絲欄指法釋》）與推算音高。任何一字都可以修改、插入、刪除；修改存在瀏覽器裏，可匯出 JSON 分享，也可匯入別人的版本。

兩部分都有中文、English 兩種介面，在頁面上方切換，或在網址加 `?lang=en`。幽蘭頁裏按「在拼字台打開」，可把該字帶回拼字台。

### 使用

打開 `index.html` 即可，不需要其他檔案；開啟 GitHub Pages 後也可直接在線使用。

- 輸入碼沿用 JianZiPu 字型的寫法，例：`s7.6k5`（名指七徽六分勾五弦）、`0k3`（散勾三弦）、`fys9k5`（泛音）、`v9qf45`（大指九徽全扶四五弦）、`shang7.9`（上七徽九分）。
- 定弦：正調（一弦 C）、正調一弦 D、慢角調、蕤賓調。

### 檔案

| 檔案 | 內容 | 授權 |
|---|---|---|
| `index.html` | 整個網頁：拼字台＋幽蘭特例，字型、資料、授權全文皆內嵌 | 程式 MIT，見 `LICENSE`；字型與幽蘭文字另見下文 |
| `src/workbench.html` | 拼字台原始檔（合併前） | MIT |
| `src/youlan-data.js` | 幽蘭轉寫資料：文字譜原文、減字碼、今讀、注、推算音高、指法表（由程式產生） | 見下文「資料來源」 |
| `src/JianZiPu.woff2` | JianZiPu 字型轉為 WOFF2 格式，供內嵌之用，字形未改 | SIL OFL 1.1 |
| `tools/youlan/` | 幽蘭轉寫程式（Python） | MIT |
| `tools/make_single.py` | 把拼字台、幽蘭頁、字型與資料合成 `index.html` | MIT |
| `JianZiPu.ttf` | JianZiPu 字型 v3.301，© 2021–2026 Nancy Yi Liang, Nellodee LLC；部分字形源自全字庫正楷體（© 2023 中華民國數位發展部，政府資料開放授權條款 1.0） | SIL OFL 1.1，見 `OFL.txt` |
| `OFL.txt` | 字型授權全文 | — |

字型原始專案：<https://github.com/neuralfirings/jianzipu> · <https://jianzipufont.com>

### 資料來源與說明

- 《碣石調幽蘭》的文字依 John Thompson 整理的標點本（<http://www.silkqin.com/02qnpu/01yl/ylorig.htm>），段、句編號從之。
- 唐譜指法原釋只錄唐人原文；英文譯文為本專案新譯。
- 轉寫是一種讀法，不是定本；推測之處在頁面上以朱點標出，方法見幽蘭頁的「說明」。
- 部件與 Unicode 的對照摘自 IRG N2728（2024-10-11）附錄，未逐條核對原表，引用請回查原文件。擘、托二字在清代部分琴譜中釋義互換，見 WG2 N5074。
- 音高以一弦＝C2（或 D2）為參考；按音依弦長比例，泛音依分音列。試聽為合成撥弦聲，僅作示意。

### 重新產生 `index.html`

```
python3 tools/youlan/build.py src   # 重算幽蘭轉寫資料
python3 tools/make_single.py        # 合成 index.html
```

需要 Python 3.9 以上，不需要其他套件。

### 待做

- [x] 英文介面
- [x] 合成單一 HTML 檔
- [ ] 撮、雙彈等和弦的部件介面
- [ ] 把部件表、N2728 對照抽成 `data/*.json`
- [ ] 依彥根本影印件逐條對勘陳仲儒《琴用指法》與烏絲欄本
- [ ] 收集讀者對幽蘭轉寫的修改（匯出的 JSON 可附在 Issue 裏）

發現錯誤或有建議，歡迎開 Issue。

### 引用

見 `CITATION.cff`。

## English

A small browser tool for composing guqin jianzi (the compressed-character tablature) from their parts, with a special case that turns the Tang longhand tablature of Jieshi diao Youlan into jianzi, phrase by phrase. Everything is in one `index.html` file, with the font, data and licence text inlined, so it can go straight onto Neocities or GitHub Pages.

### Two parts

- The workbench (what you see on opening). Click a string and a hui on the qin face, choose the left-hand finger, the right-hand stroke and any ornaments, and get the composed character, a reading, the pitch (from string-length ratios at the hui) and an audio preview. Characters can be collected into a vertical score and copied out as codes. Add `?code=s7.6k5` to the address to open a given character.
- The special case, Jieshi diao Youlan (the link at the top of the workbench, or add `#youlan` to the address). All 46 phrases are shown with the longhand on the left and jianzi on the right. Click a character for its reading, the source clause, the Tang definition (from the Qinyong zhifa scroll in the Hikone Castle Museum and from Wang Mengshu’s Wusilan zhifa shi) and its estimated pitch. Any character can be edited, inserted or deleted. Edits stay in the browser; export them as JSON to share, or import someone else’s.

Both parts have Chinese and English interfaces: switch at the top of the page, or add `?lang=en` to the address. On the Youlan page, “Open in workbench” takes a character back to the workbench.

### Use

Open `index.html`; no other file is needed. Or turn on GitHub Pages.

- Codes follow the JianZiPu font: `s7.6k5` (ring finger at hui 7.6, gōu on string 5), `0k3` (open string 3, gōu), `fys9k5` (harmonic), `v9qf45` (thumb at hui 9, quán fú on strings 4 and 5), `shang7.9` (slide up to hui 7.9).
- Tunings: zhèngdiào (string 1 = C), zhèngdiào with string 1 on D, mànjiǎo, ruíbīn.

### Files

| File | What it is | Licence |
|---|---|---|
| `index.html` | the whole site: workbench plus the Youlan special case, with font, data and licence inlined | code MIT, see `LICENSE`; font and Youlan text as below |
| `src/workbench.html` | the workbench source, before merging | MIT |
| `src/youlan-data.js` | the Youlan transcription data: longhand text, jianzi codes, readings, notes, estimated pitches, technique table (generated) | see “Sources and notes” |
| `src/JianZiPu.woff2` | the JianZiPu font converted to WOFF2 for inlining; glyphs unchanged | SIL OFL 1.1 |
| `tools/youlan/` | the Python converter for Youlan | MIT |
| `tools/make_single.py` | merges the workbench, the Youlan page, the font and the data into `index.html` | MIT |
| `JianZiPu.ttf` | the JianZiPu font v3.301, © 2021–2026 Nancy Yi Liang, Nellodee LLC; some glyphs derive from TW-Kai (© 2023 Ministry of Digital Affairs, Taiwan; Open Government Data License 1.0) | SIL OFL 1.1, see `OFL.txt` |
| `OFL.txt` | the font licence | — |

Font project: <https://github.com/neuralfirings/jianzipu> · <https://jianzipufont.com>

### Sources and notes

- The Youlan text follows John Thompson’s punctuated transcription (<http://www.silkqin.com/02qnpu/01yl/ylorig.htm>), with his section and phrase numbers.
- Tang technique definitions are quoted in the original; the English translations are new to this project.
- The transcription is one reading, not an edition. Guesses are marked with red dots on the page, and the method is set out under “Method” on the Youlan page.
- The component-to-Unicode table is excerpted from the appendix of IRG N2728 (2024-10-11) and has not been checked line by line; please consult the original. On the swapped meanings of bò and tuō in some Qing handbooks, see WG2 N5074.
- Pitches take string 1 = C2 (or D2); stopped notes follow string-length ratios and harmonics the harmonic series. Playback is a synthesised sketch.

### Rebuilding `index.html`

```
python3 tools/youlan/build.py src   # regenerate the Youlan data
python3 tools/make_single.py        # write index.html
```

Python 3.9 or later; no other packages.

### Roadmap

- [x] English interface
- [x] Everything in a single HTML file
- [ ] A parts interface for chords such as cuō and shuāng tán
- [ ] Move the component and N2728 tables into `data/*.json`
- [ ] Collate the Chen Zhongru section of the Hikone scroll against the Wusilan text, entry by entry
- [ ] Collect readers’ corrections to the Youlan transcription (exported JSON can be attached to an Issue)

Corrections and suggestions are welcome via Issues.

### Citation

See `CITATION.cff`.
