# CSV の `subnet` 列を IP アドレスとマスクに分割

`split_subnet_csv.py` は、CSV の `subnet` 列を `ipaddress` と `subnetmask` の2列に置き換えます。Python 3.8 以降が必要です。追加のパッケージは不要です。

## 入出力例

入力:

```csv
name,subnet
office,192.0.2.0 255.255.255.0
empty,
```

出力:

```csv
name,ipaddress,subnetmask
office,192.0.2.0,255.255.255.0
empty,,
```

ヘッダーには `subnet` 列が1つ必要です。すでに `ipaddress` または `subnetmask` 列がある CSV は処理できません。`subnet` の値は空欄、または空白で区切った2項目です。CIDR 表記（例：`192.0.2.0/24`）の変換や、IP アドレス・マスクの妥当性チェックは行いません。

## 実行方法

リポジトリのルートから実行します。

```powershell
python .\split_subnet_csv\split_subnet_csv.py .\addresses.csv
python .\split_subnet_csv\split_subnet_csv.py .\addresses.csv -o .\subnets.csv --encoding cp932
```

| オプション | 説明 |
| --- | --- |
| `-o` / `--output` | 出力ファイル。省略時は入力ファイルの隣に `<入力名>_split.csv` を作成します。 |
| `--encoding` | 入力の文字コード。既定は `utf-8-sig`。 |

出力は BOM 付き UTF-8 の CSV です。出力先のフォルダは事前に用意してください。同名の出力ファイルは上書きされます。
