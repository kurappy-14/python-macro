#!/usr/bin/env python3
"""CSVの2列目にある二重引用符の区切りを、個別の列に展開する。"""

import argparse
import csv
import tempfile
from itertools import chain
from pathlib import Path


def split_second_column(source, output, encoding, has_header):
    with source.open(encoding=encoding, newline="") as input_stream:
        reader = csv.reader(input_stream, strict=True)
        first_row = next((row for row in reader if row), [])
        column_count = len(first_row)
        if column_count < 2:
            raise ValueError("入力CSVには2列以上必要です。")

        header = first_row if has_header else None
        rows = []
        split_width = 1
        data_rows = reader if has_header else chain([first_row], reader)
        for row in data_rows:
            if not row:
                continue
            if len(row) != column_count:
                raise ValueError(
                    f"{reader.line_num} 行目: 列数が最初の行と一致しません。"
                )
            # CSV内の "" は csv.reader が1文字の " に復元する。
            values = row[1].split('"')
            rows.append((row, values))
            split_width = max(split_width, len(values))

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=output.parent, delete=False
        ) as output_stream:
            temporary_path = Path(output_stream.name)
            writer = csv.writer(output_stream)
            if header is not None:
                if split_width > 1:
                    header[1:2] = [
                        f"{header[1]}_{number}" for number in range(1, split_width + 1)
                    ]
                writer.writerow(header)

            for row, values in rows:
                row[1:2] = values + [""] * (split_width - len(values))
                writer.writerow(row)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path, help="入力するCSVのパス")
    parser.add_argument("-o", "--output", type=Path, help="出力するCSVのパス")
    parser.add_argument("--encoding", default="utf-8-sig", help="入力の文字コード（既定: UTF-8）")
    parser.add_argument("--no-header", action="store_true", help="先頭行もデータとして扱う")
    args = parser.parse_args()

    source = args.csv_file
    output = args.output or source.with_name(f"{source.stem}_split.csv")
    try:
        if output.resolve() == source.resolve() or (
            output.exists() and source.exists() and output.samefile(source)
        ):
            raise ValueError("入力と出力には異なるファイルを指定してください。")
        count = split_second_column(source, output, args.encoding, not args.no_header)
    except (OSError, ValueError, LookupError, csv.Error) as error:
        parser.exit(1, f"エラー: {error}\n")
    print(f"{count} 件を出力しました: {output}")


if __name__ == "__main__":
    main()
