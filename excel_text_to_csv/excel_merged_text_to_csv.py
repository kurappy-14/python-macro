#!/usr/bin/env python3
"""Excelの結合セルを含むタブ区切りテキストを2列のCSVに変換する。"""

import argparse
import csv
import tempfile
from pathlib import Path


def grouped_rows(reader):
    heading = None
    values = []

    for row in reader:
        if not any(row):
            continue

        first_cell = row[0]
        if first_cell and first_cell != heading:
            if heading is not None:
                yield heading, " ".join(values)
            heading = first_cell
            values = []
        elif heading is None:
            raise ValueError(f"{reader.line_num} 行目: 1列目の見出しがありません。")

        for value in row[1:]:
            if value:
                escaped_value = value.replace('"', '""')
                values.append(f'"{escaped_value}"')

    if heading is not None:
        yield heading, " ".join(values)


def convert_excel_text(source, output, encoding):
    temporary_path = None
    try:
        with source.open(encoding=encoding, newline="") as input_stream:
            reader = csv.reader(input_stream, delimiter="\t", strict=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", dir=output.parent, delete=False
            ) as output_stream:
                temporary_path = Path(output_stream.name)
                writer = csv.writer(output_stream)
                count = 0
                for row in grouped_rows(reader):
                    writer.writerow(row)
                    count += 1
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text_file", type=Path, help="入力するテキストファイルのパス")
    parser.add_argument("-o", "--output", type=Path, help="出力するCSVのパス")
    parser.add_argument("--encoding", default="utf-8-sig", help="入力の文字コード（既定: UTF-8）")
    args = parser.parse_args()

    source = args.text_file
    output = args.output or source.with_suffix(".csv")
    try:
        if output.resolve() == source.resolve() or (
            output.exists() and source.exists() and output.samefile(source)
        ):
            raise ValueError("入力と出力には異なるファイルを指定してください。")
        count = convert_excel_text(source, output, args.encoding)
    except (OSError, ValueError, LookupError, csv.Error) as error:
        parser.exit(1, f"エラー: {error}\n")
    print(f"{count} 行を出力しました: {output}")


if __name__ == "__main__":
    main()
