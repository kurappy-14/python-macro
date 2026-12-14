#!/usr/bin/env python3
"""CSVの2列目にある二重引用符の区切りを、個別の列に展開する。"""

import argparse
import csv
import re
import tempfile
from itertools import chain
from pathlib import Path


QUOTED_VALUES = r'"[^"]*"(?:[ \t]+"[^"]*")+'
RAW_SECOND_COLUMN = re.compile(
    r'(?P<prefix>(?:"(?:[^"\r\n]|"")*"|[^",\r\n]*),)[ \t]*'
    r'(?P<values>"[^"\r\n]*"(?:[ \t]+"[^"\r\n]*")+)[ \t]*(?=[,\r\n]|\Z)'
)


def read_rows(input_stream):
    line_number = 0
    for first_line in input_stream:
        match = RAW_SECOND_COLUMN.match(first_line)
        if match:
            # 個別に引用された値を、CSVとして有効な1つのフィールドに直す。
            escaped = match["values"].replace('"', '""')
            first_line = f'{match["prefix"]}"{escaped}"{first_line[match.end():]}'

        reader = csv.reader(chain([first_line], input_stream), strict=True)
        row = next(reader)
        line_number += reader.line_num
        if row:
            yield line_number, row


def split_values(field):
    if re.fullmatch(QUOTED_VALUES, field.strip(" \t")):
        return re.findall(r'"([^"]*)"', field)
    # CSV内の "" は csv.reader が1文字の " に復元する。
    # 復元後に引用符で挟まれた空白は、区切りの一部として扱う。
    return re.split(r'"[ \t]+"|"', field)


def split_second_column(source, output, encoding, has_header):
    with source.open(encoding=encoding, newline="") as input_stream:
        reader = read_rows(input_stream)
        first_record = next(reader, (0, []))
        _, first_row = first_record
        column_count = len(first_row)
        if column_count < 2:
            raise ValueError("入力CSVには2列以上必要です。")

        header = first_row if has_header else None
        rows = []
        split_width = 1
        data_rows = reader if has_header else chain([first_record], reader)
        for line_number, row in data_rows:
            if len(row) != column_count:
                raise ValueError(
                    f"{line_number} 行目: 列数が最初の行と一致しません。"
                )
            values = split_values(row[1])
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
