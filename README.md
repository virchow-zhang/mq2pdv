# mq2pdv

**MaxQuant DIA → PDV 谱图可视化桥接工具**

让 **MaxQuant 2.7+ 的 DIA (MaxDIA) 搜库结果** 能直接用 **PDV (Proteomics Data Viewer)** 查看和导出带 b/y 离子标注的二级质谱图。

## 为什么需要它

MaxQuant 和 PDV 都是广泛使用的免费开源蛋白质组学工具，但 **MaxQuant 2.7 的 DIA 输出格式变化**导致两者脱节：

| 问题 | 说明 |
|---|---|
| `msms.txt` 精简为 4 列 | MaxQuant 2.7 DIA 的 `msms.txt` 只有 `Matches/Intensities/Score/id`，不含 `Raw file`/`Scan number`，PDV 的 MaxQuant 导入器无法解析 |
| 缺少 `andromeda` 目录 | PDV 按旧版 MaxQuant 目录结构（含 `andromeda/*.apl`）解析，新版 DIA 没有该目录 |

**mq2pdv** 从 MaxQuant 的 `evidence.txt` 重建 PDV 可用的标准 **pepXML + MGF**，让 MaxQuant DIA 用户直接获得 PDV 的标注谱图，无需改动任何现有软件。

## 兼容性踩坑（已解决）

| 坑 | 解决 |
|---|---|
| PDV 报 `Spectrum '0' not found` | `spectrumNativeID` = **真实 scan 号**（PDV 按 MGF 谱图 TITLE=scan 匹配） |
| 谱图文件找不到（下划线变空格） | MGF/pepXML 文件名用**连字符 `-`**（PDV 会把 `_` 转空格） |
| PDV 报 `Failed to parse PepXML` | `spectrum_query index` **全局唯一**（PDV 用 SQLite，`index` 是主键，DIA 多 PSM 共享 scan 时会冲突） |
| PDV 空指针 | 每条 `spectrum_query` 必须含 `spectrum` 属性（PDV 执行 `spectrumId.split(".")`） |

## 安装

```bash
pip install -r requirements.txt
```

依赖：`pandas`、`numpy`（可选 `pyteomics` 用于 mzML/mzXML 谱图提取）。

## 用法

### 1. 转换（MaxQuant evidence.txt → pepXML + MGF）

```bash
python -m mq2pdv convert /path/to/MaxQuant/combined/txt -o outdir
# 或直接给 evidence.txt
python -m mq2pdv convert /path/to/evidence.txt -o outdir
```

输出到 `outdir/`:
- `pdv_mq.pep.xml` — 标准 pepXML（每条 PSM 一个 spectrum_query）
- `<raw>.mgf` — 每个样本的 DIA 谱图（TITLE=scan 号）

> MGF 谱图默认从 MseExtract / pyteomics 提取；若只想要 pepXML（配合已有 MGF），可传入自定义 `spectrum_reader`。

### 2. 用 PDV 查看

```bash
python -m mq2pdv open -j /path/to/PDV.jar
```

在 PDV **Database Searching** 对话框中**同时**选择：
- **Identification file** → `outdir/pdv_mq.pep.xml`
- **Spectrum file** → 对应的 `<raw>.mgf`

加载后左侧 PSM 表列出全部肽段，点选即显示带 b/y 标注的谱图，可导出。

### 3. 命令行批量导出指定蛋白谱图

```bash
python -m mq2pdv export outdir/pdv_mq.pep.xml outdir P06537 -j /path/to/PDV.jar
```

输出 PNG + TIFF（默认），按样本分子目录。

## Python API

```python
from mq2pdv import convert_evidence, export_protein_spectra

# 转换
res = convert_evidence("evidence.txt", out_dir="out")
print(res["pepXML"], res["n_psm"])

# 导出蛋白谱图
export_protein_spectra(
    pepxml="out/pdv_mq.pep.xml", mgf_dir="out", protein="P06537",
    out_dir="out", pdv_jar="D:/Program Files/PDV-2.6.0/PDV-2.6.0.jar",
)
```

## 测试

```bash
python -m pytest tests/ -v
```

### 实测验证 (MaxQuant 2.7.5 DIA, Orbitrap Astral)

在独立 MaxQuant 搜库结果上端到端验证:
- `convert`: 28.3 万 PSM → pepXML + 4 个样本 MGF (506/511/513/508 谱图)
- `export P06537` (NR3C1): 42 张标注谱图 (PNG + TIFF), 4 样本分布 10/9/11/12
- `export Q62261` (高丰度蛋白): 808 张标注谱图, 全部正确

## 许可证

MIT。PDV 与 MaxQuant 均为独立第三方软件，版权归各自作者。

## 引用

- MaxQuant: Cox & Mann, Nat. Biotechnol. 2008; Tyanova et al., Nat. Methods 2016
- PDV: Li et al., Bioinformatics 2019 (doi:10.1093/bioinformatics/bty770)
