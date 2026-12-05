#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 ARC-1 中文译文与英文原文的结构保真度。

逐篇比对：
  - 代码围栏数量（且必须成对）
  - 标题数量与标题层级序列
  - 表格行数（以 `|` 开头的行）
  - 列表项数量
  - 每个代码块的内容与原文逐字一致
  - 代码块内不含中文（注释也保持英文）

用法：
    python xfan-mcp-sap/tools/verify-structure.py
退出码 0 = 全部通过，1 = 有失配。
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.environ.get("ARC1_SRC", os.path.join(ROOT, "..", ".tmp", "arc-1", "docs_page"))
ZH = os.path.join(ROOT, "docs_page_zh")

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CJK = re.compile(r"[一-鿿]")
HEADING = re.compile(r"^#{1,6} ")
LISTITEM = re.compile(r"^\s*([-*+]|\d+\.)\s")


def analyze(text):
    """返回 (统计, 代码块列表)。"""
    stats = {"fences": 0, "headings": [], "table": 0, "list": 0}
    blocks = []
    inside = False
    cur = None
    for line in text.split("\n"):
        if FENCE.match(line):
            stats["fences"] += 1
            if inside:
                blocks.append("\n".join(cur))
                cur = None
            else:
                cur = []
            inside = not inside
            continue
        if inside:
            cur.append(line)
            continue
        if HEADING.match(line):
            stats["headings"].append(len(line) - len(line.lstrip("#")))
        if line.startswith("|"):
            stats["table"] += 1
        if LISTITEM.match(line):
            stats["list"] += 1
    return stats, blocks


def main():
    if not os.path.isdir(SRC):
        print(f"找不到英文原文目录：{SRC}")
        print("先执行：git clone --depth 1 https://github.com/arc-mcp/arc-1.git .tmp/arc-1")
        return 2

    src_files = sorted(f for f in os.listdir(SRC) if f.endswith(".md"))
    zh_files = sorted(f for f in os.listdir(ZH) if f.endswith(".md"))
    problems = []
    checked = 0

    for f in src_files:
        zh_path = os.path.join(ZH, f)
        if not os.path.exists(zh_path):
            problems.append((f, "缺少译文"))
            continue
        checked += 1
        s_text = open(os.path.join(SRC, f), encoding="utf-8").read()
        z_text = open(zh_path, encoding="utf-8").read()
        s, s_blocks = analyze(s_text)
        z, z_blocks = analyze(z_text)

        if s["fences"] != z["fences"]:
            problems.append((f, f"代码围栏数 {s['fences']} -> {z['fences']}"))
        if s["fences"] % 2:
            problems.append((f, "译文代码围栏不成对"))
        if s["headings"] != z["headings"]:
            problems.append((f, f"标题结构不一致（英文 {len(s['headings'])} / 中文 {len(z['headings'])}）"))
        if s["table"] != z["table"]:
            problems.append((f, f"表格行数 {s['table']} -> {z['table']}"))
        if s["list"] != z["list"]:
            problems.append((f, f"列表项数 {s['list']} -> {z['list']}"))
        if len(s_blocks) != len(z_blocks):
            problems.append((f, f"代码块数 {len(s_blocks)} -> {len(z_blocks)}"))
        else:
            for i, (a, b) in enumerate(zip(s_blocks, z_blocks)):
                if a != b:
                    problems.append((f, f"第 {i + 1} 个代码块与原文不一致"))
                    break
        for i, b in enumerate(z_blocks):
            if CJK.search(b):
                problems.append((f, f"第 {i + 1} 个代码块内含中文"))
                break

    extra = [f for f in zh_files if f not in src_files]
    if extra:
        problems.append(("-", f"译文目录多出文件：{extra}"))

    if problems:
        print(f"发现 {len(problems)} 处问题：")
        for f, msg in problems:
            print(f"  {f}: {msg}")
        return 1

    print(f"{checked} 篇文档结构校验全部通过"
          f"（代码块逐字一致、标题层级一致、表格行数一致、列表项数一致、代码块内无中文）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
