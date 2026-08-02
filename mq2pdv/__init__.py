# -*- coding: utf-8 -*-
"""mq2pdv - 把 MaxQuant (2.7+ DIA) 结果桥接到 PDV 可视化。

MaxQuant 2.7 的 DIA (MaxDIA) 输出与 PDV 不兼容:
  - msms.txt 精简为 4 列 (Matches/Intensities/Score/id), 不含 Raw file/Scan number
  - 无旧版 andromeda 目录 (PDV 的 MaxQuant 导入器按旧版结构解析)
本库从 MaxQuant 的 evidence.txt 重建 PDV 可用的标准 pepXML + MGF 谱图。
"""

from .converter import convert_evidence, convert_maxquant_dir, build_pepxml, build_mgf
from .pdv import export_protein_spectra, pdv_available

__version__ = "0.1.0"
__all__ = [
    "convert_evidence",
    "convert_maxquant_dir",
    "build_pepxml",
    "build_mgf",
    "export_protein_spectra",
    "pdv_available",
]
