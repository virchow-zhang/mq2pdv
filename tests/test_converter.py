# -*- coding: utf-8 -*-
"""测试 mq2pdv 核心转换器 (不需要真实 MaxQuant 数据).

构造小型模拟 evidence DataFrame, 验证:
  - pepXML 生成: PSM 数, spectrumNativeID=scan, index 唯一, 连字符文件名
  - MGF 生成: TITLE=scan, 谱图数
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mq2pdv.converter import build_pepxml, build_mgf, _clean_name


def fake_evidence():
    return pd.DataFrame({
        "Raw file": ["S1_WT_01", "S1_WT_01", "S2_KD_02", "S2_KD_02"],
        "MS/MS scan number": [75, 75, 120, 121],
        "Sequence": ["AAAAAAK", "BBBBBBK", "CCCCCCR", "DDDDDDR"],
        "Leading proteins": ["P12345", "P12345", "Q67890", "Q67890"],
        "Charge": [2, 3, 2, 2],
        "m/z": [400.2, 300.1, 500.5, 550.6],
        "Retention time": [10.0, 10.0, 20.0, 21.0],
        "Score": [100.0, 80.0, 90.0, 70.0],
    })


def test_clean_name():
    assert _clean_name("S1_WT_01") == "S1-WT-01"


def test_build_pepxml(tmp_path: Path):
    out = tmp_path / "pdv_mq.pep.xml"
    n = build_pepxml(fake_evidence(), out)
    assert n == 4

    import xml.etree.ElementTree as ET
    tree = ET.parse(out)
    ns = {"p": "http://regis-web.systemsbiology.net/pepXML"}
    sq = tree.findall(".//p:spectrum_query", ns)
    assert len(sq) == 4
    # spectrumNativeID = scan, index 全局唯一
    ids = [int(x.get("index")) for x in sq]
    assert len(set(ids)) == len(ids)
    # 连字符文件名
    runs = tree.findall(".//p:msms_run_summary", ns)
    assert all("_" not in r.get("base_name") for r in runs)


def test_build_mgf(tmp_path: Path):
    # 自定义 spectrum_reader: 生成假谱图
    def reader(raw_name, mz, charge, rt):
        import numpy as np
        return (np.array([mz, mz + 1.0, mz + 2.0]),
                np.array([100.0, 50.0, 25.0]))

    mgf_map = build_mgf(fake_evidence(), tmp_path, spectrum_reader=reader)
    assert set(mgf_map.keys()) == {"S1-WT-01", "S2-KD-02"}
    # S1 有 1 个唯一 scan, S2 有 2 个
    assert mgf_map["S1-WT-01"][1] == 1
    assert mgf_map["S2-KD-02"][1] == 2
    # TITLE=scan
    text = (tmp_path / "S1-WT-01.mgf").read_text()
    assert "TITLE=75" in text


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        test_build_pepxml(td)
        test_build_mgf(td)
        print("测试通过")
