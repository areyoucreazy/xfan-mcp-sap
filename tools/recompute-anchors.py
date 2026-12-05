#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重算 ARC-1 中文文档的标题锚点，并改写正文里的锚点链接。

背景：中文标题生成的锚点和英文标题不同（"只读语法检查" vs
"read-only-syntax-checks"），翻译后照抄的 `[文字](other.md#read-only-syntax-checks)`
会全部失效。本脚本：

1. 用 Python-Markdown 渲染英文原文（默认 slugify）取到每个标题的英文锚点；
2. 用中文站点的 slugify（xfan-mcp-sap/zh_slugify.py）渲染中文译文取到中文锚点；
3. 建立 英文锚点 -> 中文锚点 的映射；
4. 改写中文文档里的 `xxx.md#anchor` 和 `#anchor` 链接；
5. 复核每个改写后的锚点在目标文档里都真实存在。

用法：
    python xfan-mcp-sap/tools/recompute-anchors.py            # 改写并校验
    python xfan-mcp-sap/tools/recompute-anchors.py --check    # 只校验，不改写
"""

import argparse
import os
import re
import sys

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from zh_slugify import slugify  # noqa: E402

SRC = os.environ.get("ARC1_SRC", os.path.join(ROOT, "..", ".tmp", "arc-1", "docs_page"))
ZH = os.path.join(ROOT, "docs_page_zh")

MD_EXTS = [
    "admonition",
    "pymdownx.details",
    "pymdownx.superfences",
    "pymdownx.highlight",
    "pymdownx.tabbed",
    "tables",
    "toc",
]

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LINK = re.compile(r"\]\(([^()\s]+)\)")


def heading_ids(text, slug):
    """渲染文档，返回按出现顺序排列的标题锚点 id。"""
    html = markdown.markdown(
        text,
        extensions=MD_EXTS,
        extension_configs={"toc": {"permalink": True, "slugify": slug}},
    )
    return re.findall(r'<h[1-6][^>]*\bid="([^"]*)"', html)


def split_fences(lines):
    """把行分成 (是否在代码块内, 行) 两组。"""
    out = []
    inside = False
    for line in lines:
        if FENCE.match(line):
            inside = not inside
            out.append((True, line))
        else:
            out.append((inside, line))
    return out


def broken_links_in(dirpath):
    """英文站自身就存在的失效锚点集合（上游文档的链接漂移）。"""
    files = sorted(f for f in os.listdir(dirpath) if f.endswith(".md"))
    ids = {}
    for f in files:
        text = open(os.path.join(dirpath, f), encoding="utf-8").read()
        ids[f] = set(heading_ids(text, lambda v, s: slugify(v, s, unicode=False)))
    out = set()
    for f in files:
        text = open(os.path.join(dirpath, f), encoding="utf-8").read()
        for inside, line in split_fences(text.split("\n")):
            if inside:
                continue
            for m in LINK.finditer(line):
                target = m.group(1)
                if target.startswith(("http://", "https://", "mailto:")) or "#" not in target:
                    continue
                path_part, _, anchor = target.partition("#")
                doc = f if path_part == "" else path_part
                if doc not in ids:
                    continue
                if anchor not in ids[doc]:
                    out.add((f, anchor))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验不改写")
    args = ap.parse_args()

    src_files = sorted(f for f in os.listdir(SRC) if f.endswith(".md"))
    zh_files = sorted(f for f in os.listdir(ZH) if f.endswith(".md"))
    missing = [f for f in src_files if f not in zh_files]
    if missing:
        print("缺少译文:", missing)
        return 1

    # 1) 建映射
    amap = {}  # 文档名 -> {英文锚点: 中文锚点}
    zh_ids = {}  # 文档名 -> set(中文锚点)
    for f in zh_files:
        src_text = open(os.path.join(SRC, f), encoding="utf-8").read()
        zh_text = open(os.path.join(ZH, f), encoding="utf-8").read()
        s_ids = heading_ids(src_text, lambda v, s: slugify(v, s, unicode=False))
        z_ids = heading_ids(zh_text, slugify)
        if len(s_ids) != len(z_ids):
            print(f"标题数量不一致 {f}: 英文 {len(s_ids)} / 中文 {len(z_ids)}")
            return 1
        amap[f] = dict(zip(s_ids, z_ids))
        zh_ids[f] = set(z_ids)

    # 2) 改写链接
    changed = 0
    for f in zh_files:
        path = os.path.join(ZH, f)
        lines = open(path, encoding="utf-8").read().split("\n")
        out = []
        for inside, line in split_fences(lines):
            if not inside:
                def repl(m):
                    nonlocal changed
                    target = m.group(1)
                    if target.startswith(("http://", "https://", "mailto:")):
                        return m.group(0)
                    if "#" not in target:
                        return m.group(0)
                    path_part, _, anchor = target.partition("#")
                    if path_part == "":
                        doc = f
                    else:
                        doc = path_part
                        if not doc.endswith(".md"):
                            return m.group(0)
                        if doc not in amap:
                            return m.group(0)
                    new = amap[doc].get(anchor, anchor)
                    if new != anchor:
                        changed += 1
                    return "](" + (path_part + "#" + new if path_part else "#" + new) + ")"
                line = LINK.sub(repl, line)
            out.append(line)
        if not args.check:
            open(path, "w", encoding="utf-8").write("\n".join(out))

    # 3) 校验：本地锚点链接都要在目标文档里真实存在
    def broken_links():
        out = set()
        for f in zh_files:
            text = open(os.path.join(ZH, f), encoding="utf-8").read()
            for inside, line in split_fences(text.split("\n")):
                if inside:
                    continue
                for m in LINK.finditer(line):
                    target = m.group(1)
                    if target.startswith(("http://", "https://", "mailto:")) or "#" not in target:
                        continue
                    path_part, _, anchor = target.partition("#")
                    doc = f if path_part == "" else path_part
                    if doc not in zh_ids:
                        continue
                    if anchor not in zh_ids[doc]:
                        out.add((f, anchor))
        return out

    zh_broken = broken_links()
    src_broken = broken_links_in(SRC)
    introduced = zh_broken - src_broken

    if introduced:
        print(f"翻译引入了 {len(introduced)} 处失效锚点：")
        for f, a in sorted(introduced)[:40]:
            print(f"  {f} -> #{a}")
        return 1

    print(f"文档 {len(zh_files)} 篇；映射锚点 {sum(len(v) for v in amap.values())} 个；"
          f"改写链接 {changed} 处。")
    print(f"失效锚点 {len(zh_broken)} 处，与英文站自身的失效锚点完全一致"
          f"（上游文档链接漂移，非翻译引入）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
