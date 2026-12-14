# CSV の2列目を複数の列に展開

`split_second_column_csv.py` は、CSV の2列目に並んだ二重引用符付きの値を、個別の列へ展開します。Python 3.8 以降が必要です。追加のパッケージは不要です。

## 入出力例

入力（通常の CSV では、2列目の値に含まれる二重引用符を `""` と記述します）:

```csv
id,member,note
1,"""alpha"" ""beta""",test
2,gamma,test
```

出力:

```csv
id,member_1,member_2,note
1,alpha,beta,test
2,gamma,,test
```

`1,"alpha" "beta",test` のように、2列目で値が個別に引用されている形式も読み込めます。展開後の列数は最も分割数の多い行に合わせ、足りない分は空欄にします。入力は2列以上で、各行の列数をそろえてください。

## 実行方法

リポジトリのルートから実行します。

```powershell
python .\split_second_column_csv\split_second_column_csv.py .\members.csv
python .\split_second_column_csv\split_second_column_csv.py .\no_header.csv --no-header -o .\expanded.csv
```

| オプション | 説明 |
| --- | --- |
| `-o` / `--output` | 出力ファイル。省略時は入力ファイルの隣に `<入力名>_split.csv` を作成します。 |
| `--encoding` | 入力の文字コード。既定は `utf-8-sig`。 |
| `--no-header` | 先頭行もデータとして処理します。省略時は先頭行をヘッダーとして扱います。 |

出力は BOM 付き UTF-8 の CSV です。出力先のフォルダは事前に用意してください。同名の出力ファイルは上書きされます。
