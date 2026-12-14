#!/usr/bin/env python3
"""2つのCSVを行順に関係なく突合し、集計テキストと差分CSVを出力する。"""

import argparse
import csv
from collections import Counter
from pathlib import Path


def read_rows(path, encoding, columns=None):
    """ヘッダーを確認し、列順をそろえた行の出現回数を数える。"""
    with path.open(encoding=encoding, newline="") as source:
        reader = csv.reader(source, strict=True)
        try:
            header = next(reader, [])
            if not header or any(not name for name in header):
                raise ValueError("空欄のないヘッダーが必要です。")
            if len(set(header)) != len(header):
                raise ValueError("ヘッダーに同じ列名が複数あります。")

            if columns is None:
                columns = header
            positions = {name: index for index, name in enumerate(header)}
            missing = [name for name in columns if name not in positions]
            extra = [name for name in header if name not in columns]
            if missing or extra:
                raise ValueError(f"列名が一致しません（不足: {missing!r}、余分: {extra!r}）。")
            order = [positions[name] for name in columns]

            counts = Counter()
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(
                        f"列数が一致しません（期待: {len(header)}、実際: {len(row)}）。"
                    )
                counts[tuple(row[index] for index in order)] += 1
        except (csv.Error, ValueError) as error:
            raise ValueError(f"{path}（{max(1, reader.line_num)}行目付近）: {error}") from error

    return columns, counts


def write_results(file_a, file_b, columns, rows_a, rows_b, summary_path, diff_path):
    only_a = rows_a - rows_b
    only_b = rows_b - rows_a
    total_a = sum(rows_a.values())
    total_b = sum(rows_b.values())
    excess_a = sum(only_a.values())
    excess_b = sum(only_b.values())
    matched = total_a - excess_a
    same = not (only_a or only_b)

    diff_header = list(columns)
    for name in ("A出現回数", "B出現回数", "差分件数", "超過側"):
        while name in diff_header:
            name = f"突合_{name}"
        diff_header.append(name)

    with diff_path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(diff_header)
        for side, excess in (("A", only_a), ("B", only_b)):
            for row, count in excess.items():
                writer.writerow((*row, rows_a[row], rows_b[row], count, side))

    summary_path.write_text(
        f"判定: {'一致' if same else '不一致'}\n"
        f"A: {file_a}\n"
        f"B: {file_b}\n"
        f"Aの総データ行数: {total_a}\n"
        f"Bの総データ行数: {total_b}\n"
        f"一致件数: {matched}\n"
        f"A側の差分件数: {excess_a}\n"
        f"B側の差分件数: {excess_b}\n",
        encoding="utf-8",
    )
    return same


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_a", type=Path, help="比較するCSV（A）")
    parser.add_argument("file_b", type=Path, help="比較するCSV（B）")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("."), help="出力先")
    parser.add_argument("--encoding-a", default="utf-8-sig", help="Aの文字コード")
    parser.add_argument("--encoding-b", default="utf-8-sig", help="Bの文字コード")
    args = parser.parse_args()

    summary_path = args.output_dir / "突合結果.txt"
    diff_path = args.output_dir / "差分.csv"
    try:
        columns, rows_a = read_rows(args.file_a, args.encoding_a)
        _, rows_b = read_rows(args.file_b, args.encoding_b, columns)
        for output_path, other_path in (
            (summary_path, args.file_a),
            (summary_path, args.file_b),
            (diff_path, args.file_a),
            (diff_path, args.file_b),
            (summary_path, diff_path),
        ):
            if output_path.resolve() == other_path.resolve() or (
                output_path.exists() and other_path.exists() and output_path.samefile(other_path)
            ):
                raise ValueError(f"出力先が入力または別の出力先と重複しています: {output_path}")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        same = write_results(
            args.file_a, args.file_b, columns, rows_a, rows_b, summary_path, diff_path
        )
    except (OSError, ValueError, LookupError) as error:
        parser.exit(2, f"エラー: {error}\n")

    print(f"{'一致' if same else '不一致'}: {summary_path} / {diff_path}")
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
