# mq2pdv

**Bridge MaxQuant DIA results to PDV spectrum visualization**
**将 MaxQuant DIA 搜库结果桥接至 PDV 谱图可视化**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

`mq2pdv` 是一个轻量、无侵入的转换工具，让 **MaxQuant 2.7+ 的 DIA (MaxDIA) 搜库结果** 能直接用 **PDV (Proteomics Data Viewer)** 查看和导出带 b/y 离子标注的二级质谱图。

`mq2pdv` is a lightweight, non-intrusive converter that makes **MaxQuant 2.7+ DIA (MaxDIA) search results** directly viewable in **PDV (Proteomics Data Viewer)** with annotated b/y ion spectra.

---

## 目录 / Table of Contents

- [为什么需要它 / Why](#为什么需要它--why)
- [核心价值 / Key Values](#核心价值--key-values)
- [兼容性说明 / Compatibility](#兼容性说明--compatibility)
- [安装 / Installation](#安装--installation)
- [快速上手 / Quick Start](#快速上手--quick-start)
- [命令行用法 / CLI Usage](#命令行用法--cli-usage)
- [Python API](#python-api)
- [在 PDV 中操作 / Working with PDV](#在-pdv-中操作--working-with-pdv)
- [兼容性踩坑（重要）/ Gotchas](#兼容性踩坑重要--gotchas)
- [项目结构 / Project Structure](#项目结构--project-structure)
- [测试 / Testing](#测试--testing)
- [实测验证 / Validation](#实测验证--validation)
- [常见问题 / FAQ](#常见问题--faq)
- [许可证 / License](#许可证--license)
- [引用 / Citation](#引用--citation)

---

## 为什么需要它 / Why

MaxQuant 和 PDV 都是蛋白质组学领域广泛使用的**免费开源**工具：

- **MaxQuant** (CoxLab) — 最流行的免费搜库软件，2.7 起新增 **MaxDIA** 支持 DIA 数据分析
- **PDV** (wenbostar) — 轻量、可交互的质谱图可视化工具（支持 mzIdentML / pepXML / MaxQuant 结果）

然而，**MaxQuant 2.7 的 DIA 输出格式发生了变更**，导致这两个工具之间出现断裂：

| 问题 / Issue | 说明 / Detail |
|---|---|
| `msms.txt` 精简为 4 列 | MaxQuant 2.7 DIA 的 `msms.txt` 只有 `Matches / Intensities / Score / id`，缺少 `Raw file` / `Scan number` 列，PDV 的 MaxQuant 导入器无法解析 |
| 缺少 `andromeda` 目录 | PDV 按旧版 MaxQuant 目录结构（含 `andromeda/*.apl`）解析，新版 DIA 输出没有该目录 |

**mq2pdv** 从 MaxQuant 的 `evidence.txt`（含全部 PSM 与扫描信息）重建 PDV 可用的标准 **pepXML + MGF**，使 MaxQuant DIA 用户无需付费软件即可获得 PDV 的标注谱图。

---

## 核心价值 / Key Values

- ✅ **免费开源** — 完全衔接两个免费工具，无付费依赖
- ✅ **无侵入** — 不修改 MaxQuant 或 PDV 任何代码，纯数据桥接
- ✅ **完整谱图** — 支持全部 PSM（28 万+），不止单个蛋白
- ✅ **双格式导出** — PNG + TIFF，满足投稿要求
- ✅ **命令行 + Python API** — 可脚本化、可集成到分析流程

---

## 兼容性说明 / Compatibility

| 组件 / Component | 版本 / Version | 说明 / Note |
|---|---|---|
| MaxQuant | 2.7+ (DIA / MaxDIA) | 读取 `combined/txt/evidence.txt` |
| PDV | 2.2.3 / 2.6.0 | 通过标准 pepXML + MGF 交互 |
| Python | 3.9+ | pandas, numpy |
| 谱图提取 | 可选 | 见 [MGF 谱图](#mgf-谱图-mgf-spectra) |

---

## 安装 / Installation

```bash
pip install -r requirements.txt
# 或完整安装
pip install .
```

依赖 / Dependencies:
- `pandas`, `numpy` — 核心
- `pyteomics`（可选）— 从 mzML / mzXML 提取谱图

---

## 快速上手 / Quick Start

### 1. 转换（生成 PDV 可读文件）/ Convert (prepare PDV-readable files)

```bash
# 从 MaxQuant 结果目录（自动找 evidence.txt）
python -m mq2pdv convert /path/to/MaxQuant/combined/txt -o outdir

# 或直接指定 evidence.txt
python -m mq2pdv convert /path/to/evidence.txt -o outdir
```

输出 / Output:
```
outdir/
├── pdv_mq.pep.xml      # 标准 pepXML（每条 PSM 一个 spectrum_query）
└── <raw>.mgf           # 每个样本的 DIA 谱图（TITLE = scan 号）
```

### 2. 在 PDV 中查看 / View in PDV

启动 PDV，点击 **Database Searching**，同时选择：

| 字段 / Field | 选择 / Select |
|---|---|
| Identification file | `outdir/pdv_mq.pep.xml` |
| Spectrum file | 对应的 `<raw>.mgf` |

加载后左侧 PSM 表列出全部肽段，点选即显示带 b/y 标注的谱图，可导出。

### 3. 命令行批量导出蛋白谱图 / Batch export a protein's spectra

```bash
python -m mq2pdv export outdir/pdv_mq.pep.xml outdir P06537 -j /path/to/PDV.jar
```

输出 PNG + TIFF（默认），按样本分子目录。

---

## 命令行用法 / CLI Usage

```
用法 / Usage:
  python -m mq2pdv convert <evidence或目录> -o <outdir> [options]
  python -m mq2pdv export <pepxml> <mgf_dir> <protein> [options]
  python -m mq2pdv open -j <PDV.jar>
```

### convert 参数 / convert options

| 参数 / Option | 说明 / Detail |
|---|---|
| `evidence` | `evidence.txt` 路径 或 `combined/txt` 目录 |
| `-o, --out` | 输出目录（默认 `mq2pdv_out`） |
| `--raw` | 仅处理指定 raw 文件 |
| `--raw-dir` | `.raw` 文件目录（供 MGF 提取） |
| `--mgf-dir` | 复用已有 MGF 目录（不重新提取） |
| `--skip-mgf` | 只生成 pepXML，不处理 MGF |

### export 参数 / export options

| 参数 / Option | 说明 / Detail |
|---|---|
| `pepxml` | convert 生成的 pepXML |
| `mgf_dir` | MGF 所在目录 |
| `protein` | 蛋白组 ID（如 `P06537`） |
| `-o, --out` | 输出目录 |
| `-j, --pdv-jar` | PDV jar 路径 |
| `--fmt` | 输出格式，逗号分隔（默认 `png,tiff`） |

---

## Python API

```python
from mq2pdv import convert_evidence, convert_maxquant_dir, export_protein_spectra

# 1) 转换
res = convert_maxquant_dir("/path/to/combined/txt", out_dir="out")
print(res["pepXML"])          # 输出 pepXML 路径
print(res["n_psm"])           # PSM 数量
for rf, (mgf, n) in res["mgf"].items():
    print(rf, mgf, n)         # 每样本 MGF 路径与谱图数

# 2) 用 PDV 批量导出蛋白谱图
export_protein_spectra(
    pepxml="out/pdv_mq.pep.xml",
    mgf_dir="out",
    protein="P06537",
    out_dir="out",
    pdv_jar="D:/Program Files/PDV-2.6.0/PDV-2.6.0.jar",
)
```

---

## 在 PDV 中操作 / Working with PDV

PDV 是 Java 应用，提供 GUI 与命令行两种模式：

### GUI 模式 / GUI mode

1. 启动 PDV（`java -jar PDV.jar`）
2. 点击启动页的 **Database Searching**
3. 在对话框中**同时**选择：
   - **Identification file** → `pdv_mq.pep.xml`
   - **Spectrum file** → 对应样本的 `<raw>.mgf`
4. 左侧浏览全部 PSM，点选即显示标注谱图，可 Export（PNG / TIFF / PDF）

### 命令行模式 / CLI mode

mq2pdv 已封装 `export` 子命令，内部调用 PDV 命令行批量出图，无需人工操作 GUI。

---

## 兼容性踩坑（重要）/ Gotchas

这些是我们针对 PDV 2.2.3 / 2.6.0 实测总结的关键点，缺一不可：

| # | 坑 / Pitfall | 症状 / Symptom | 解决 / Fix |
|---|---|---|---|
| 1 | `spectrumNativeID` 用位置索引而非真实 scan | `Spectrum '0' in mgf file '...' not found!` | 用**真实 scan 号**（PDV 按 MGF 谱图 TITLE=scan 匹配） |
| 2 | 文件名含下划线 `_` | 谱图文件找不到（PDV 把 `_` 转空格） | 文件名用**连字符 `-`** |
| 3 | `spectrum_query index` 重复 | `Failed to parse PepXML file`（SQLite 主键冲突） | `index` **全局唯一**（DIA 多 PSM 共享 scan） |
| 4 | 缺 `spectrum` 属性 | 空指针异常 | 每条 `spectrum_query` 带 `spectrum="<raw>.mgf"` |

---

## MGF 谱图 / MGF Spectra

PDV 需要谱图文件来展示质谱峰。`mq2pdv` 支持三种谱图来源：

1. **复用已有 MGF**（推荐，最快）：`--mgf-dir <dir>`
2. **从 mzML / mzXML 提取**：`--raw-dir <dir>`（需 `pyteomics`）
3. **自定义提取器**：Python API 传入 `spectrum_reader` 函数

> 对 Thermo `.raw`，建议先用 ThermoRawFileParser / MseExtract 转成 mzML 或 MGF，再复用。

---

## 项目结构 / Project Structure

```
mq2pdv/
├── mq2pdv/                  # 核心包
│   ├── __init__.py          # 公开 API
│   ├── converter.py         # evidence.txt → pepXML + MGF
│   ├── pdv.py               # PDV 交互（批量导出 / 启动 GUI）
│   └── __main__.py          # CLI 入口
├── examples/
│   └── basic_usage.py       # API 用法示例
├── tests/
│   └── test_converter.py    # 核心逻辑测试
├── README.md
├── LICENSE                  # MIT
├── pyproject.toml
├── requirements.txt
└── .gitignore
```

---

## 测试 / Testing

```bash
python -m pytest tests/ -v
# 或直接运行
python tests/test_converter.py
```

---

## 实测验证 / Validation

在**独立**的 MaxQuant 2.7.5 DIA（Orbitrap Astral）搜库结果上端到端验证：

| 项目 / Item | 结果 / Result |
|---|---|
| convert（pepXML） | 28.3 万 PSM 全部转换 |
| convert（MGF） | 4 样本 506/511/513/508 谱图 |
| export P06537（NR3C1） | 42 张标注谱图（PNG+TIFF），10/9/11/12 分布 |
| export Q62261（高丰度蛋白） | 808 张标注谱图，全部成功 |
| 独立数据集适配 | 不同搜库结果均正确适配 |

---

## 常见问题 / FAQ

**Q: PDV 打不开 MaxQuant 原始结果？**
A: 是 MaxQuant 2.7 DIA 输出格式变更所致，`mq2pdv` 正是为此而生。请先用 `convert` 生成 pepXML + MGF。

**Q: 必须提供 MGF 吗？**
A: 是的，PDV 展示质谱峰需要谱图数据。可用 `--mgf-dir` 复用已有 MGF，或用 pyteomics 从 mzML 提取。

**Q: 支持 DDA 数据吗？**
A: 支持。DDA 的 evidence.txt 同样含 Raw file / Scan number，逻辑一致。

**Q: 生成的谱图是 PDV 风格吗？**
A: 是的，谱图由 PDV 自身渲染，含 b/y 离子标注，与 PDV 原生输出完全一致。

---

## 许可证 / License

MIT — 见 [LICENSE](LICENSE)。PDV 与 MaxQuant 均为独立第三方软件，版权归各自作者。

## 引用 / Citation

如果本项目对你的研究有帮助，请考虑引用：

- MaxQuant: Cox & Mann, *Nat. Biotechnol.* 2008; Tyanova et al., *Nat. Methods* 2016
- PDV: Li et al., *Bioinformatics* 2019, doi:10.1093/bioinformatics/bty770
- mq2pdv: 本项目（欢迎引用本 GitHub 仓库）
