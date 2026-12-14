#!/usr/bin/env python3
"""Excelから貼り付けたタブ区切りテキストをCSVに変換する。"""

import argparse
import csv
import re
import tempfile
from pathlib import Path


def format_cell(value):
    if "\n" not in value:
        return value

    # Excelがセル全体を引用している場合は、元のセル値に戻す。
    quoted_cell = re.fullmatch(r'"((?:[^"]|"")*)"', value)
    if quoted_cell is not None:
        value = quoted_cell[1].replace('""', '"')

    parts = (part.replace('"', '""') for part in value.split("\n"))
    return " ".join(f'"{part}"' for part in parts)


def convert_excel_text(source, output, encoding):
    temporary_path = None
    try:
        # CRLFだけを行区切りにし、セル内のLFは読み取り時に残す。
        with source.open(encoding=encoding, newline="\r\n") as input_stream:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", dir=output.parent, delete=False
            ) as output_stream:
                temporary_path = Path(output_stream.name)
                writer = csv.writer(output_stream)
                count = 0
                for line in input_stream:
                    cells = line.removesuffix("\r\n").split("\t")
                    writer.writerow(format_cell(cell) for cell in cells)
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
