# arXiv Paper Crawler

爬取 arXiv 论文 PDF，自动解析提取结构并保存到文件夹。

## 功能

1. **搜索下载** — arXiv API 搜索，下载 10 篇论文 PDF
2. **PDF 解析** — 提取标题、摘要、正文、图片、表格、参考文献
3. **文件组织** — 一篇论文一个文件夹，文字以 JSON 存储
4. **命名规则** — `{序号}_{第一作者姓氏}_{年份}/`

## 输出结构

```
papers/
  _index.json                    ← 所有论文总索引
  01_Author_2023/
    paper.pdf                    ← 原始 PDF
    paper.json                   ← 元数据（标题、作者、年份、链接）
    abstract.json                ← 摘要
    summary.json                 ← 统计（字数、图片数、表格数）
    text/                        ← 各章节 JSON
      abstract.json
      introduction.json
      body.json
      conclusion.json
      references.json
    images/                      ← 提取的图片
    tables.json                  ← 表格摘要
```

## 安装依赖

```bash
pip install requests pdfplumber
# 可选：图片提取
pip install PyMuPDF
```

## 运行

```bash
# 默认搜索 "robot learning"，下载 10 篇
python main.py

# 自定义搜索词
# 修改 main.py 中的 QUERY 和 MAX_PAPERS 变量
```

## 注意事项

- arXiv API 有频率限制，批量下载时会自动间隔
- PDF 解析依赖 pdfplumber，复杂的公式和排版可能解析不完整
- 参考文献提取基于正则匹配 "References" 标题，格式差异大的论文可能漏掉
