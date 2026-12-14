#!/usr/bin/env python3
"""CSV の subnet 列を ipaddress 列と subnetmask 列に分離する。"""

import argparse
import csv
import tempfile
from pathlib import Path


def split_subnet_csv(source, output, encoding):
    temporary_path = None
    try:
        with source.open(encoding=encoding, newline="") as input_stream:
            reader = csv.reader(input_stream, strict=True)
            columns = next(reader, [])
            if columns.count("subnet") != 1:
                raise ValueError("ヘッダーに subnet 列が1つ必要です。")
            new_columns = ["ipaddress", "subnetmask"]
            for column in new_columns:
                if column in columns:
                    raise ValueError(f"ヘッダーに {column} 列がすでに存在します。")
            subnet_index = columns.index("subnet")
            columns[subnet_index:subnet_index + 1] = new_columns

            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", dir=output.parent, delete=False
            ) as output_stream:
                temporary_path = Path(output_stream.name)
                writer = csv.writer(output_stream)
                writer.writerow(columns)
                count = 0
                for row in reader:
                    if not row:
                        continue
                    if len(row) != len(columns) - 1:
                        raise ValueError(f"{reader.line_num} 行目: 列数がヘッダーと一致しません。")
                    values = row[subnet_index].split()
                    if not values:
                        values = ["", ""]
                    if len(values) != 2:
                        raise ValueError(
                            f"{reader.line_num} 行目: subnet は空欄か、空白区切りの2項目にしてください。"
                        )
                    row[subnet_index:subnet_index + 1] = values
                    writer.writerow(row)
                    count += 1
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="入力する CSV のパス")
    parser.add_argument("-o", "--output", type=Path, help="出力する CSV のパス")
    parser.add_argument("--encoding", default="utf-8-sig", help="入力の文字コード（既定: UTF-8）")
    args = parser.parse_args()
    source = args.csv_file
    output = args.output or source.with_name(f"{source.stem}_split.csv")
    try:
        if output.resolve() == source.resolve() or (
            output.exists() and source.exists() and output.samefile(source)
        ):
            raise ValueError("入力と出力には異なるファイルを指定してください。")
        count = split_subnet_csv(source, output, args.encoding)
    except (OSError, ValueError, LookupError, csv.Error) as error:
        parser.exit(1, f"エラー: {error}\n")
    print(f"{count} 件を出力しました: {output}")


if __name__ == "__main__":
    main()
