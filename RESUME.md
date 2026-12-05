状态: 已完成
任务: 把 arc-mcp/arc-1 官方文档（docs_page/，55 篇）翻译成中文，产出可直接构建的中文站点
下一步: 无待办。后续动作 = 跟上游同步后重跑三道校验（见 README.md「上游更新后的同步流程」）

---

## 成果

- `docs_page_zh/` —— 55 篇中文文档，文件名与英文站一一对应；另含 `llms.txt`
- `_parts/` —— 78 个翻译分片存档（长文档切分产物），不参与构建
- `mkdocs.yml` + `overrides/` + `zh_slugify.py` —— 中文站点配置
- `tools/verify-structure.py`、`tools/recompute-anchors.py` —— 两道机械校验
- `翻译规范.md` —— 翻译准则 + 分片/合并/锚点流程

## 质量状态

- 结构保真 55/55 通过（代码块逐字一致、标题层级一致、表格行数一致、列表项数一致、代码块内无中文）
- 中文站失效锚点 111 处，与英文站自身失效锚点**完全一致**（上游链接漂移，非翻译引入）

## 关键决策

- 代码块内（含注释）一律保留英文 —— 依据 `翻译规范.md`
- 锚点不靠猜：`zh_slugify.py` 保留 Unicode，英文站用 Python-Markdown 默认 ASCII slugify
- 合并后的整篇由脚本按 part 顺序拼接 + 校验后落盘，校验不过就不写

## 坑

- **mkdocs-material 装不上**：pip 装 mkdocs-material 很慢/易失败。没装也能做校验 ——
  `verify-structure.py` 和 `recompute-anchors.py` 只依赖 `markdown` + `pymdownx`。
- **默认 slugify 吃掉中文**：Python-Markdown 先做 NFKD + ASCII 编码，
  "较旧的 SAP 后端" → "sap"，"只读语法检查" → ""。中文站必须覆盖 `toc.slugify`。
- **本地 clone 在 `.tmp/arc-1`**（不是 git 仓库根目录），`git pull` 更新原文。

## 原文位置

`.tmp/arc-1/docs_page/`（`git clone --depth 1 https://github.com/arc-mcp/arc-1.git .tmp/arc-1`）
