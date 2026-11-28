# 幽蘭轉寫程式 · Youlan converter

## 中文

在本資料夾執行：

```
python3 parse.py        # 轉寫並列出未能處理的小句，另存 youlan.json
python3 check.py        # 用譜中的「應」檢驗推算音高（需先執行 parse.py）
python3 dump.py 1.6     # 列出某一句的轉寫結果，方便核對
python3 build.py ../..  # 重新產生上兩層的 youlan-data.js 與 youlan.html
```

需要 Python 3.9 以上，不需要其他套件。

- `ylorig.txt`：文字譜原文，依 John Thompson 的標點本（silkqin.com）。
- `seg.py`：分段、分句。
- `parse.py`：左手狀態機與轉寫規則。
- `overrides.py`：個別小句的展開與更正；每一條都會在頁面上以朱點說明理由。
- `gloss.py`：指法表（唐人原釋與英文新譯）。
- `en.py`：今讀、注、存疑理由的英文版；新增的中文句式若沒有對應英文，`build.py` 會停下報錯。
- `youlan_template.html`：頁面模板。

## English

Run in this folder:

```
python3 parse.py        # convert, list any clause it cannot handle, and save youlan.json
python3 check.py        # test the estimated pitches against the score's 應 marks (run parse.py first)
python3 dump.py 1.6     # print the conversion of one phrase for checking
python3 build.py ../..  # rebuild youlan-data.js and youlan.html two folders up
```

Python 3.9 or later; no other packages.

- `ylorig.txt`: the longhand text, after John Thompson's punctuated transcription (silkqin.com).
- `seg.py`: splits sections, phrases and clauses.
- `parse.py`: the left-hand state machine and conversion rules.
- `overrides.py`: expansions and corrections for single clauses; each one is explained on the page with a red dot.
- `gloss.py`: the technique table (Tang definitions and new English translations).
- `en.py`: English versions of readings, notes and reasons for doubt; `build.py` stops with an error if a Chinese pattern has no English counterpart.
- `youlan_template.html`: the page template.
