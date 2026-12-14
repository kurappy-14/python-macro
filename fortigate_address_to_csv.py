#!/usr/bin/env python3
"""FortiGate のフルコンフィグからアドレス、アドレスグループ、ポリシーを CSV に出力する。"""

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path


FIRST_COLUMNS = {
    "address": ("vdom", "name", "type", "subnet", "start-ip", "end-ip", "fqdn", "comment"),
    "addrgrp": ("vdom", "name", "type", "member", "comment"),
    "policy": (
        "vdom", "policyid", "name", "status", "srcintf", "dstintf", "srcaddr",
        "dstaddr", "action", "schedule", "service", "nat", "logtraffic", "comments",
    ),
}
COMMAND = re.compile(r"^\s*(config|edit|next|end|set)(?=\s|$)")
# 引用符内の空白・改行・エスケープを含む FortiOS の引数を読み取る。
TOKEN = re.compile(
    r"""\s*("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(?=[^"'])(?:\\.|[^\s\\])+)(?=\s|$)""",
    re.DOTALL,
)
ESCAPED = re.compile(r"""\\([\\'" \t])""")


def read_commands(lines):
    """コマンド名、引用符を含む引数、開始行番号を順に返す。"""
    pending = None
    for line_number, line in enumerate(lines, 1):
        if pending is None:
            match = COMMAND.match(line)
            if match is None:
                continue
            command = match[1]
            start_line = line_number
            arguments = []
            pending = line[match.end():]
        else:
            pending += line

        while pending.strip():
            token = TOKEN.match(pending)
            if token is None:
                break
            arguments.append(token[1])
            pending = pending[token.end():]
        else:
            yield command, arguments, start_line
            pending = None

    if pending is not None:
        raise ValueError(f"{start_line} 行目の引数を読み取れません（引用符などを確認してください）。")


def decode_token(token):
    if token.startswith(('"', "'")):
        token = token[1:-1]
    return ESCAPED.sub(r"\1", token)


def read_objects(lines, target_section, edit_column="name"):
    stack = []
    rows = []
    section_depth = None
    found_section = False
    row = None
    for command, arguments, line_number in read_commands(lines):
        if command == "config":
            section = " ".join(map(decode_token, arguments))
            stack.append(("config", section))
            if section == target_section and section_depth is None:
                section_depth = len(stack)
                found_section = True
        elif command == "edit":
            if len(arguments) != 1:
                raise ValueError(f"{line_number} 行目の edit に名前または ID が1つ必要です。")
            edit_key = decode_token(arguments[0])
            if len(stack) == section_depth:
                vdom = next(
                    (
                        entry[1]
                        for parent, entry in zip(stack, stack[1:])
                        if parent == ("config", "vdom") and entry[0] == "edit"
                    ),
                    "",
                )
                row = {"vdom": vdom, edit_column: edit_key}
            stack.append(("edit", edit_key))
        elif command == "set" and row is not None:
            if not arguments:
                raise ValueError(f"{line_number} 行目の set に項目名が必要です。")
            field, *values = arguments
            field = decode_token(field)
            # tagging などの入れ子も、親セクションと edit 名を含む列にする。
            path = ""
            for kind, name in stack[section_depth + 1:]:
                if kind == "config":
                    path += f"{name}."
                else:
                    path = path.removesuffix(".") + f"[{json.dumps(name, ensure_ascii=False)}]."
            if not path and field in ("vdom", edit_column):
                path = "set."
            row[path + field] = decode_token(values[0]) if len(values) == 1 else " ".join(values)
        elif command in ("next", "end"):
            expected = "edit" if command == "next" else "config"
            if not stack or stack[-1][0] != expected:
                raise ValueError(f"{line_number} 行目の {command} に対応する開始行がありません。")
            if section_depth is not None:
                if command == "next" and len(stack) == section_depth + 1:
                    rows.append(row)
                    row = None
                elif command == "end" and len(stack) == section_depth:
                    section_depth = None
            stack.pop()

    if section_depth is not None:
        raise ValueError(f"config {target_section} を閉じる end が見つかりません。")
    if not found_section:
        raise ValueError(f"config {target_section} が見つかりません。")
    return rows


def write_csv(output, rows, first_columns):
    columns = dict.fromkeys(first_columns)
    for row in rows:
        columns.update(dict.fromkeys(row))

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=output.parent, delete=False
        ) as stream:
            temporary_path = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=list(columns))
            writer.writeheader()
            writer.writerows(rows)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="入力するフルコンフィグのパス")
    parser.add_argument("-o", "--output", type=Path, help="出力する CSV のパス")
    parser.add_argument(
        "--section", choices=FIRST_COLUMNS, default="address",
        help="抽出する config firewall セクション（既定: address）",
    )
    parser.add_argument("--encoding", default="utf-8-sig", help="入力の文字コード（既定: UTF-8）")
    args = parser.parse_args()
    output = args.output or args.config.with_name(f"{args.config.stem}_firewall_{args.section}.csv")
    edit_column = "policyid" if args.section == "policy" else "name"
    try:
        if output.resolve() == args.config.resolve() or (
            output.exists() and output.samefile(args.config)
        ):
            raise ValueError("入力と出力には異なるファイルを指定してください。")
        with args.config.open(encoding=args.encoding) as stream:
            rows = read_objects(stream, f"firewall {args.section}", edit_column)
        write_csv(output, rows, FIRST_COLUMNS[args.section])
    except (OSError, ValueError, LookupError) as error:
        parser.exit(1, f"エラー: {error}\n")
    print(f"{len(rows)} 件を出力しました: {output}")


if __name__ == "__main__":
    main()
