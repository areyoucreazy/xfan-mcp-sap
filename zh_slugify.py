"""中文站点的标题锚点生成函数。

Python-Markdown 默认的 slugify 会先做 NFKD + ASCII 编码，中文会被整段丢掉
（"较旧的 SAP 后端" → "sap"），中文站点根本没法用。

这里保留 Python-Markdown 的其余行为（去标点、小写、空格折叠成 `-`），
只是不再丢弃非 ASCII 字符：

- 纯 ASCII 标题的锚点与英文站完全一致（例如 "Read-only syntax checks"
  → "read-only-syntax-checks"）
- 中文标题保留汉字（例如 "只读语法检查" → "只读语法检查"）

在 mkdocs.yml 中这样启用：

    markdown_extensions:
      - toc:
          permalink: true
          slugify: !!python/name:zh_slugify.slugify
"""

import re
import unicodedata

# 与 Python-Markdown 默认实现一致：只保留单词字符、空格和连字符
_INVALID = re.compile(r'[^\w\s-]', re.UNICODE)


def slugify(value, separator, unicode=True):
    """生成锚点 id。unicode=False 时退回 Python-Markdown 的 ASCII 行为。"""
    if not unicode:
        value = unicodedata.normalize('NFKD', value)
        value = value.encode('ascii', 'ignore').decode('ascii')
    else:
        value = unicodedata.normalize('NFKC', value)
    value = _INVALID.sub('', value).strip().lower()
    return re.sub(r'[{}\s]+'.format(re.escape(separator)), separator, value)
