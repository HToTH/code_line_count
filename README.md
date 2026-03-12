# 代码审计行数统计工具

这是一个使用 Python 编写的目录统计脚本，用于做代码审计时快速统计多个项目的代码行数、总行数，以及实际被计入的文件类型分布。

脚本文件：`count_audit_lines.py`

## 功能说明

- 输入一个根目录，默认将其下的一级子目录视为不同项目
- 统计每个项目的文件数和代码总行数
- 统计整体和各项目的文件类型分布
- 自动排除常见无关目录
- 自动跳过二进制文件
- 生成 Markdown 格式报告，便于归档、发送或粘贴到审计文档中

## 默认排除目录

以下目录默认不会被统计：

- `.git`
- `.idea`
- `.svn`
- `.hg`
- `.venv`
- `venv`
- `__pycache__`
- `node_modules`
- `target`
- `build`
- `dist`
- `out`

## 统计口径

- 统计对象是非二进制文本文件
- 行数按文件物理行数统计
- 默认把输入目录下的一级子目录当作不同项目
- 如果输入目录本身没有子项目但有文件，则把该目录当作一个项目统计
- 文件类型优先按后缀识别；没有后缀的文件按文件名识别，例如 `dockerfile`

## 环境要求

- Python 3.9 及以上

## 使用方法

最常用的命令：

```bash
python3 count_audit_lines.py /你的目录
```

如果输入目录根下也有需要统计的代码文件，可以加上：

```bash
python3 count_audit_lines.py /你的目录 --include-root-files
```

如果要自定义 Markdown 报告输出位置：

```bash
python3 count_audit_lines.py /你的目录 --report-file /你的路径/report.md
```

如果要覆盖默认排除目录：

```bash
python3 count_audit_lines.py /你的目录 --exclude .git node_modules dist build
```

## 输出内容

终端输出包含：

- 项目汇总表
- 整体文件类型统计
- Markdown 报告保存路径

默认会在当前目录生成：

```text
audit_line_report.md
```

Markdown 报告内容包含：

- 项目汇总
- 整体文件类型统计
- 各项目的文件类型统计

## 示例

```bash
python3 count_audit_lines.py /Users/halo/Downloads/test2026
```

示例终端输出：

```text
项目          文件数    代码行数
-----------------------
dd-system  2171  240737
-----------------------
TOTAL      2171  240737

整体文件类型统计:
文件类型                  文件数    代码行数
---------------------------------
.java                1336  196927
.xml                  363   33673
.json                 426    7049
...

详细报告已写入: /Users/halo/Downloads/code_line_count/audit_line_report.md
```

## 适用场景

- 代码审计前的工作量评估
- 多项目目录的代码规模统计
- 审计报告中的基础数据整理
- 需要快速确认本次统计到底包含了哪些文件类型
