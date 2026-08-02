# -*- coding: utf-8 -*-
"""PDV (Proteomics Data Viewer) 交互: 批量导出指定蛋白谱图 + 启动 GUI."""
from __future__ import annotations

import subprocess
from pathlib import Path


def pdv_available(pdv_jar: Path | str) -> bool:
    """检查 PDV jar 是否存在"""
    return Path(pdv_jar).exists()


def export_protein_spectra(pepxml: Path, mgf_dir: Path, protein: str,
                           out_dir: Path, pdv_jar: Path | str,
                           scan_file_dir: Path | None = None,
                           raw_filter: str | None = None,
                           fmts=("png", "tiff"),
                           width=800, height=400, cutoff=3,
                           timeout: int = 600) -> int:
    """用 PDV 命令行批量导出指定蛋白 (Leading proteins 列) 的全部谱图。

    Parameters
    ----------
    pepxml : Path
        转换生成的 pepXML
    mgf_dir : Path
        含 <raw>.mgf 的目录 (文件名用连字符)
    protein : str
        蛋白组 ID, 如 "P06537" (对应 evidence 的 Leading proteins 列)
    out_dir : Path
        输出目录
    pdv_jar : Path | str
        PDV 可执行 jar, 如 "D:/Program Files/PDV-2.6.0/PDV-2.6.0.jar"
    raw_filter : str | None
        仅导出指定 raw
    fmts : tuple
        输出格式 ("png", "tiff", "pdf" ...)
    width/height/cutoff : int
        PDV 出图参数 (像素宽/高, 标注强度百分位阈值)

    Returns
    -------
    int : 导出的谱图数 (按 raw 计)
    """
    import pandas as pd

    pepxml = Path(pepxml)
    mgf_dir = Path(mgf_dir)
    out_dir = Path(out_dir)
    pdv_jar = str(pdv_jar)

    # 从 pepXML 提取该蛋白的 PSM 的 scan 号 (按 raw)
    import xml.etree.ElementTree as ET
    tree = ET.parse(pepxml)
    ns = {"p": "http://regis-web.systemsbiology.net/pepXML"}
    by_run = {}
    for run in tree.findall(".//p:msms_run_summary", ns):
        rf = run.get("base_name")
        hits = set()
        for sq in run.findall("p:spectrum_query", ns):
            for hit in sq.findall(".//p:search_hit", ns):
                if hit.get("protein") == protein:
                    hits.add(int(sq.get("spectrumNativeID")))
                    break
        if hits:
            by_run[rf] = sorted(hits)

    if not by_run:
        # 尝试从 evidence.txt 找 (更可靠)
        print("pepXML 中未找到, 请确认 protein ID 与 Leading proteins 一致")

    scan_root = out_dir / f"{protein}_scans"
    out_root = out_dir / f"{protein}_out"
    scan_root.mkdir(parents=True, exist_ok=True)
    out_root.mkdir(parents=True, exist_ok=True)

    total = 0
    for rf, scans in by_run.items():
        if raw_filter and rf != raw_filter.replace("_", "-"):
            continue
        mgf = mgf_dir / f"{rf}.mgf"
        if not mgf.exists():
            print(f"  [skip] 缺 MGF: {mgf.name}")
            continue
        scanfile = scan_root / f"{rf}.txt"
        with open(scanfile, "w") as f:
            for s in scans:
                f.write(f"{s}\n")
        for fmt in fmts:
            outdir = out_root / rf
            outdir.mkdir(parents=True, exist_ok=True)
            cmd = ["java", "-Xmx6g", "-jar", pdv_jar,
                   "-r", str(pepxml), "-rt", "2",
                   "-s", str(mgf), "-st", "1",
                   "-i", str(scanfile), "-k", "s",
                   "-o", str(outdir), "-ft", fmt,
                   "-fw", str(width), "-fh", str(height), "-c", str(cutoff)]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                print(f"   [{fmt}] PDV 错误: {r.stderr[-200:]}")
        n = len(list((out_root / rf).glob("*.png")))
        t = len(list((out_root / rf).glob("*.tif*")))
        total += max(n, t)
        print(f"[{rf}] -> {n} PNG + {t} TIFF")
    print(f"导出完成: {total} 张谱图 -> {out_root}")
    return total


def open_pdv(pdv_jar: Path | str):
    """启动 PDV GUI"""
    subprocess.Popen(["java", "-jar", str(pdv_jar)])
    print(f"已启动 PDV: {pdv_jar}")
