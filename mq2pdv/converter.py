# -*- coding: utf-8 -*-
"""核心转换器: MaxQuant evidence.txt -> PDV 兼容 pepXML + MGF。

兼容性要点 (已针对 PDV 2.2.3 / 2.6.0 验证):
  1. spectrumNativeID = 真实 scan 号
     PDV 按 MGF 谱图 TITLE=scan 匹配; 若用位置索引会报 "Spectrum '0' not found"。
  2. 文件名下划线 -> 连字符
     PDV 会把文件名中的 '_' 替换为空格, 导致谱图文件找不到。
  3. spectrum_query index 全局唯一
     PDV 用 SQLite 存储 PSM, index 是主键 (PRIMARY KEY(PSMIndex)),
     多个 PSM 共享同一 DIA scan 时若 index 用 scan 号会主键冲突 -> "Failed to parse"。
  4. spectrum 属性必须存在
     PDV 解析时执行 spectrumId.split("\\.")[0], 缺该属性会 NullPointerException。
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape


# ---------------------------------------------------------------------------
# pepXML 生成
# ---------------------------------------------------------------------------
def _clean_name(raw_name: str) -> str:
    """PDV 会把下划线转空格, 用连字符避免匹配失败"""
    return raw_name.replace("_", "-")


def build_pepxml(evidence_df, out_pep: Path, raw_filter: str | None = None) -> int:
    """从 MaxQuant evidence DataFrame 生成 PDV 兼容 pepXML。

    Parameters
    ----------
    evidence_df : pandas.DataFrame
        MaxQuant `combined/txt/evidence.txt`, 需含列:
        Raw file, MS/MS scan number, Sequence, Leading proteins, Charge,
        m/z, Retention time, Score
    out_pep : Path
        输出 pepXML 文件路径
    raw_filter : str | None
        仅处理指定 Raw file (None = 全部)

    Returns
    -------
    int : 写入的 PSM 数量
    """
    import pandas as pd

    L = []
    A = L.append
    A('<?xml version="1.0" encoding="UTF-8"?>')
    A('<msms_pipeline_analysis xmlns="http://regis-web.systemsbiology.net/pepXML" '
      'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
      'xsi:schemaLocation="http://regis-web.systemsbiology.net/pepXML '
      'pepXML_v117.xsd" date="2026-01-01T00:00:00" '
      'summary_xml="mq2pdv.pep.xml" version="1.17">')
    A('  <analysis_summary analysis="database_search" time="2026-01-01T00:00:00">')
    A('    <search_summary base_name="mq2pdv" search_engine="MaxQuant" '
      'precursor_mass_type="monoisotopic" out_data_type="DIA" '
      'out_data="mq2pdv.mgf">')
    A('      <search_database local_path="mq2pdv.fasta" type="AA"/>')
    A('      <enzymatic_search_constraint enzyme="trypsin" '
      'max_num_internal_cleavages="2" min_number_termini="1"/>')
    A('    </search_summary>')
    A('  </analysis_summary>')

    n_psm = 0
    for rf, g in evidence_df.groupby("Raw file"):
        if raw_filter and rf != raw_filter:
            continue
        rf_clean = _clean_name(rf)
        A(f'  <msms_run_summary base_name="{escape(rf_clean)}" '
          'raw_data_type="raw" raw_data="' + escape(rf_clean) + '.mgf" '
          'msManufacturer="Thermo" msModel="Orbitrap Astral" '
          'msIonization="nanoelectrospray" msMassAnalyzer="orbitrap" '
          'msDetector="orbitrap" msFragmentation="HCD">')
        g = g.sort_values("MS/MS scan number")
        for _, r in g.iterrows():
            scan = int(r["MS/MS scan number"])
            seq = escape(str(r["Sequence"]))
            prot = escape(str(r["Leading proteins"]))
            mz = float(r["m/z"])
            z = int(r["Charge"])
            rt = float(r["Retention time"]) if pd.notna(r["Retention time"]) else 0.0
            score = float(r["Score"]) if pd.notna(r["Score"]) else 0.0
            prec_mass = mz * z
            idx = n_psm  # 全局唯一, SQLite 主键
            A(f'    <spectrum_query spectrum="{escape(rf_clean)}.mgf" '
              f'spectrumNativeID="{scan}" '
              f'start_scan="{scan}" end_scan="{scan}" '
              f'precursor_neutral_mass="{prec_mass:.6f}" assumed_charge="{z}" '
              f'index="{idx}" retention_time_sec="{rt*60:.3f}">')
            A('      <search_result>')
            A(f'        <search_hit hit_rank="1" peptide="{seq}" '
              'peptide_prev_aa="-" peptide_next_aa="-" '
              f'protein="{prot}" num_tot_proteins="1" '
              f'calc_neutral_pep_mass="{prec_mass:.6f}" massdiff="0.0" '
              f'is_rejected="0">')
            A(f'          <search_score name="score" value="{score:.4f}"/>')
            A('        </search_hit>')
            A('      </search_result>')
            A('    </spectrum_query>')
            n_psm += 1
        A('  </msms_run_summary>')
    A('</msms_pipeline_analysis>')

    out_pep.parent.mkdir(parents=True, exist_ok=True)
    with open(out_pep, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    return n_psm


# ---------------------------------------------------------------------------
# MGF 生成
# ---------------------------------------------------------------------------
def build_mgf(evidence_df, out_dir: Path,
              spectrum_reader=None, raw_dir: Path | None = None) -> dict:
    """为每个 raw 生成 MGF 谱图 (TITLE=scan 号)。

    Parameters
    ----------
    evidence_df : pandas.DataFrame
        MaxQuant evidence (需含 Raw file, MS/MS scan number, m/z, Charge,
        Retention time)
    out_dir : Path
        输出 MGF 目录
    spectrum_reader : callable, optional
        自定义谱图读取函数 spectrum_reader(raw_path, mz, charge, rt) -> (mz_arr, int_arr)。
        默认使用 MseExtract (Thermo .raw) 或 pyteomics (mzML/mzXML)。
    raw_dir : Path | None
        .raw 文件所在目录 (供默认 reader 使用)

    Returns
    -------
    dict : {raw_clean: (mgf_path, n_spectra)}
    """
    import numpy as np

    if spectrum_reader is None:
        spectrum_reader = _default_spectrum_reader(raw_dir or Path("."))

    out_dir.mkdir(parents=True, exist_ok=True)
    result = {}
    for rf, g in evidence_df.groupby("Raw file"):
        u = g.drop_duplicates("MS/MS scan number")
        scans = sorted(
            [{"scan": int(r["MS/MS scan number"]),
              "mz": float(r["m/z"]),
              "charge": int(r["Charge"]),
              "rt": float(r["Retention time"])}
             for _, r in u.iterrows()],
            key=lambda r: r["scan"])
        rf_clean = _clean_name(rf)
        mgf = out_dir / f"{rf_clean}.mgf"
        n_written = 0
        with open(mgf, "w") as f:
            for s in scans:
                spec = spectrum_reader(rf, s["mz"], s["charge"], s["rt"])
                if spec is None:
                    continue
                mzs, ints = spec
                f.write("BEGIN IONS\n")
                f.write(f"TITLE={s['scan']}\n")
                f.write(f"PEPMASS={s['mz']:.6f}\n")
                f.write(f"CHARGE={s['charge']}+\n")
                f.write(f"RTINSECONDS={s['rt']*60:.3f}\n")
                for m, i in zip(mzs, ints):
                    f.write(f"{m:.6f}\t{i:.4f}\n")
                f.write("END IONS\n")
                n_written += 1
        result[rf_clean] = (mgf, n_written)
    return result


def _default_spectrum_reader(raw_dir: Path):
    """默认谱图提取: 尝试 pyteomics 读取 mzML/mzXML 文件.

    对 Thermo .raw, 建议改用 MseExtract (见 README) 或先转成 mzML。
    返回 None 表示无法提取 (该谱图跳过)。
    """
    import numpy as np

    def reader(raw_name, mz, charge, rt):
        # 查找同名的 mzML/mzXML
        base = Path(raw_dir) / raw_name
        for ext in (".mzML", ".mzml", ".mzXML", ".mzxml"):
            cand = Path(str(base) + ext)
            if cand.exists():
                try:
                    return _read_mzml_spectrum(cand, rt, mz, charge)
                except Exception:
                    return None
        return None

    return reader


def _read_mzml_spectrum(path: Path, rt_min, mz, charge, rt_tol=0.2):
    """用 pyteomics 从 mzML/mzXML 提取指定 RT 附近的 MS2 谱图"""
    import numpy as np

    try:
        from pyteomics import mzml, mzxml
    except ImportError:
        raise RuntimeError("需要 pyteomics 读取 mzML/mzXML: pip install pyteomics")

    reader = mzml if str(path).lower().endswith(".mzml") else mzxml
    best = None
    with reader.read(str(path)) as r:
        for spec in r:
            if spec.get("ms level") != 2:
                continue
            rt = spec.get("scanList", {}).get("scan", [{}])[0].get(
                "scan start time", None) if "scanList" in spec else None
            if rt is None:
                continue
            if abs(rt - rt_min) > rt_tol:
                continue
            if spec.get("m/z array") is None:
                continue
            mzs = np.asarray(spec["m/z array"])
            ints = np.asarray(spec["intensity array"])
            if best is None or abs(rt - rt_min) < abs(best[0] - rt_min):
                best = (rt, mzs, ints)
    if best is None:
        return None
    return best[1], best[2]


# ---------------------------------------------------------------------------
# 一键转换
# ---------------------------------------------------------------------------
def convert_evidence(evidence_tsv: Path, out_dir: Path,
                     raw_filter: str | None = None,
                     spectrum_reader=None, raw_dir: Path | None = None,
                     mgf_dir: Path | None = None,
                     skip_mgf: bool = False) -> dict:
    """从 MaxQuant evidence.txt 一键生成 PDV 兼容 pepXML + MGF.

    Parameters
    ----------
    evidence_tsv : Path
        MaxQuant evidence.txt
    out_dir : Path
        输出目录 (pepXML 写到这里)
    spectrum_reader : callable, optional
        自定义谱图提取函数
    raw_dir : Path | None
        谱图源目录 (pyteomics 从 mzML/mzXML 提取)
    mgf_dir : Path | None
        若提供, 复用该目录下已有的 <raw>.mgf, 不重新提取
    skip_mgf : bool
        只生成 pepXML, 不生成/检查 MGF

    Returns
    -------
    dict : {"pepXML", "n_psm", "mgf"}
    """
    import pandas as pd

    evidence_df = pd.read_csv(evidence_tsv, sep="\t", low_memory=False)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pepxml = out_dir / "pdv_mq.pep.xml"
    n_psm = build_pepxml(evidence_df, pepxml, raw_filter=raw_filter)
    mgf_map = {}
    if not skip_mgf:
        if mgf_dir:
            mgf_dir = Path(mgf_dir)
            for rf, g in evidence_df.groupby("Raw file"):
                rf_clean = _clean_name(rf)
                f = mgf_dir / f"{rf_clean}.mgf"
                if f.exists():
                    n = sum(1 for _ in open(f) if _.startswith("BEGIN IONS"))
                    mgf_map[rf_clean] = (f, n)
        else:
            mgf_map = build_mgf(evidence_df, out_dir, spectrum_reader, raw_dir)
    return {"pepXML": pepxml, "n_psm": n_psm, "mgf": mgf_map}


def convert_maxquant_dir(maxquant_txt_dir: Path, out_dir: Path, **kwargs) -> dict:
    """从 MaxQuant combined/txt 目录 (自动找 evidence.txt) 转换。"""
    ev = Path(maxquant_txt_dir) / "evidence.txt"
    if not ev.exists():
        raise FileNotFoundError(f"evidence.txt not found in {maxquant_txt_dir}")
    return convert_evidence(ev, out_dir, **kwargs)
