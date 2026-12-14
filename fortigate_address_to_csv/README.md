# FortiGate のフルコンフィグから CSV を作成

`fortigate_address_to_csv.py` は、FortiGate のフルコンフィグをテキストファイルとして読み込み、指定したファイアウォール設定を CSV に出力します。Python 3.9 以降が必要です。追加のパッケージは不要です。

## 実行方法

リポジトリのルートから実行します。

```powershell
python .\fortigate_address_to_csv\fortigate_address_to_csv.py .\fortigate.conf
python .\fortigate_address_to_csv\fortigate_address_to_csv.py .\fortigate.conf --section addrgrp
python .\fortigate_address_to_csv\fortigate_address_to_csv.py .\fortigate.conf --section policy -o .\policies.csv
```

`--section` には1回の実行につき1種類を指定します。

| 指定値 | 抽出対象 |
| --- | --- |
| `address`（既定） | `config firewall address`：アドレス |
| `addrgrp` | `config firewall addrgrp`：アドレスグループ |
| `policy` | `config firewall policy`：ファイアウォールポリシー |

入力の文字コードは既定で `utf-8-sig` です。CP932 などの場合は `--encoding cp932` のように指定します。

## 出力

各 `edit` エントリが1行になります。VDOM 内の設定は `vdom` 列に VDOM 名を出力します。エントリの識別子はアドレスとグループでは `name`、ポリシーでは `policyid` に入り、`set` の設定項目は列として出力されます。

`-o` / `--output` を省略すると、入力ファイルの隣に `<入力名>_firewall_<セクション>.csv` が作られます（例：`fortigate_firewall_address.csv`）。出力は BOM 付き UTF-8 です。出力先のフォルダは事前に用意してください。同名の出力ファイルは上書きされます。
