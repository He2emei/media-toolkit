# media-toolkit

一个面向 AI Agent 与长期工作流复用的通用媒体工具包。

它的目标不是只解决“解析”问题，而是为常见媒体内容提供统一的基础能力，避免不同工作流反复单独寻找方案、安装依赖和重写脚本。

当前覆盖的能力包括：

- PDF 文本提取与按页读取
- 旧版 Word `.doc` 结构检查
- `DOCX` / `PPTX` 解包与 XML 读取
- Markdown 转 PDF
- 本地依赖与工具的快速复用

后续可继续扩展到：

- 图片处理
- 音频处理
- 视频处理
- 文档编辑与格式转换
- 多媒体导出与批处理

## 目录结构

```text
media-toolkit/
├── docs/
│   ├── maintenance.md
│   └── 媒体工具包说明.md
├── python-packages/
│   ├── pydeps/
│   └── vendor/
└── tools/
    ├── pandoc-3.8-windows-x86_64.zip
    └── render_markdown_to_pdf.py
```

## 当前组件

### Python 依赖

- `python-packages/vendor/pypdf`
  用于 PDF 文本提取、按页读取、基础元数据读取。
- `python-packages/pydeps/olefile`
  用于旧版 Word `.doc` 的 OLE 结构检查。

### 本地工具

- `tools/render_markdown_to_pdf.py`
  使用 Chrome / Edge 无头打印将 Markdown 导出为 PDF。
- `tools/pandoc-3.8-windows-x86_64.zip`
  用于 Markdown / 文档格式转换的外部工具包。

### 说明文档

- `docs/媒体工具包说明.md`
  当前工具包的使用说明、安装方式和调用示例。
- `docs/maintenance.md`
  工具包维护规则。

## 快速使用

### 复用本地 Python 包

```powershell
$env:PYTHONPATH = ".\\python-packages\\vendor;.\\python-packages\\pydeps"
python your_script.py
```

### 使用 Markdown 转 PDF 脚本

```powershell
python .\tools\render_markdown_to_pdf.py input.md output.pdf
```

## 维护原则

- 这个仓库是“媒体能力底座”，不是一次性压缩包。
- 应优先维护说明文档、工具脚本、版本结构和目录规范。
- 第三方依赖应尽量通过替换版本或重新整理目录维护，不建议直接手改包内部代码。
- 新增能力时，应同时补说明文档和调用示例。

## 适用场景

- 被多个工作流重复使用的媒体处理能力
- 需要快速恢复 PDF / Office / Markdown 处理能力的 Agent 工作流
- 需要本地现成依赖、又不想每次重复安装和摸索方案的项目
