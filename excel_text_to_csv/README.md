# Excel のタブ区切りテキストを CSV に変換

`excel_text_to_csv.py` は、Excel でコピーしたセル範囲を貼り付けて保存したテキストを CSV に変換します。Python 3.9 以降が必要です。追加のパッケージは不要です。

## 入力

列区切りがタブ、行区切りが CRLF のテキストを用意します。セル内の LF は行区切りとして扱わず、そのセルを `"1行目" "2行目"` のような、各行を二重引用符で囲んで空白でつないだ文字列に変換します。

## 実行方法

リポジトリのルートから実行します。

```powershell
python .\excel_text_to_csv\excel_text_to_csv.py .\paste.txt
python .\excel_text_to_csv\excel_text_to_csv.py .\paste.txt -o .\table.csv --encoding cp932
```

| オプション | 説明 |
| --- | --- |
| `-o` / `--output` | 出力ファイル。省略時は入力ファイルと同じフォルダ・同じ名前で、拡張子を `.csv` に変更します。 |
| `--encoding` | 入力の文字コード。既定は `utf-8-sig`（BOM 付き・なしの UTF-8 に対応）。 |

出力は BOM 付き UTF-8 の CSV です。指定先のフォルダは事前に用意してください。同名の出力ファイルは上書きされます。
