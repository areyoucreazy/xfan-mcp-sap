# ARC-1 官方文档中文版

[arc-mcp/arc-1](https://github.com/arc-mcp/arc-1) 的 `docs_page/` 目录中文译版。

> **出处与许可**：原文版权归 Alice Vinogradova 与贡献者所有（MIT，见
> `LICENSE.upstream-arc-1`）。本仓库是**译文**，非上游官方仓库；上游更新请以
> 英文原文为准。ARC-1 本身是 SAP ABAP Development Tools 的 MCP 代理，与 SAP 无关。

## 目录结构

| 路径 | 内容 |
|---|---|
| `docs_page_zh/` | 55 篇中文文档（与英文站一一对应，文件名保持一致）+ `llms.txt` |
| `docs_page_zh/images/`、`javascripts/`、`CNAME` | 静态资源，从英文站原样复制 |
| `_parts/` | 翻译过程中的分片存档（长文档按源码行区间切分后逐片翻译），仅作溯源用，不参与站点构建 |
| `mkdocs.yml` | 中文站点的 mkdocs 配置 |
| `overrides/main.html` | 主题覆盖（顶部公告条） |
| `zh_slugify.py` | 中文标题锚点生成函数，被 `mkdocs.yml` 引用 |
| `tools/recompute-anchors.py` | 锚点重算与链接改写脚本 |
| `翻译规范.md` | 翻译准则（术语对照表、格式保真要求） |

## 构建站点

```bash
pip install mkdocs mkdocs-material
cd xfan-mcp-sap
mkdocs serve      # 本地预览
mkdocs build      # 输出到 site/
```

英文原文在 `.tmp/arc-1/docs_page/`（`git clone --depth 1 https://github.com/arc-mcp/arc-1.git`）。
上游更新后，按下面的流程同步。

## 翻译质量校验

三道机械校验，全部可复跑：

```bash
# 1. 结构保真：代码块数 / 标题层级 / 表格行数 / 列表项数 与英文原文逐篇一致
python xfan-mcp-sap/tools/verify-structure.py

# 2. 锚点：中文标题锚点重算 + 链接改写 + 复核
python xfan-mcp-sap/tools/recompute-anchors.py --check

# 3. 站点构建：mkdocs 会报出失效链接
cd xfan-mcp-sap && mkdocs build --strict
```

当前状态：

- 55 篇文档结构校验全部通过，代码块与英文原文逐字一致
- 代码块内不保留中文（注释也保持英文）
- 中文站失效锚点 111 处，与英文站自身的失效锚点**完全相同**（上游文档链接漂移，非翻译引入）
- `mkdocs.yml` 启用了 `slugify: !!python/name:zh_slugify.slugify`。Python-Markdown 默认的 slugify 会把中文整段丢掉（"只读语法检查" → `""`），中文站必须换成保留 Unicode 的版本

## 上游更新后的同步流程

1. 拉取英文原文到 `.tmp/arc-1/`（`git pull`）
2. 对比哪些文档的标题结构变了 —— 标题数量/层级不一致时，翻译稿需要跟着改
3. 重新跑 `verify-structure.py` 定位失配的段落
4. 改完后跑 `recompute-anchors.py` 重算锚点并改写链接
5. 跑 `mkdocs build --strict` 确认没有新增失效链接
