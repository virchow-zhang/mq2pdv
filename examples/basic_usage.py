# -*- coding: utf-8 -*-
"""示例: 用 mq2pdv 桥接 MaxQuant DIA 结果到 PDV.

用法:
  python examples/basic_usage.py /path/to/MaxQuant/combined/txt outdir

可选: 用 PDV 命令行导出指定蛋白谱图 (需要本机装有 PDV).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mq2pdv import convert_maxquant_dir, export_protein_spectra

PDV_JAR = r"D:\Program Files\PDV-2.6.0\PDV-2.6.0.jar"  # 改成你的 PDV 路径


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    mq_txt = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("mq2pdv_out")

    # 1) 转换: evidence.txt -> PDV 兼容 pepXML + MGF
    res = convert_maxquant_dir(mq_txt, out)
    print(f"pepXML: {res['pepXML']} ({res['n_psm']} PSM)")
    for rf, (p, n) in res["mgf"].items():
        print(f"  MGF: {p.name} ({n} spectra)")

    # 2) (可选) 用 PDV 批量导出指定蛋白谱图
    if Path(PDV_JAR).exists():
        protein = input("要导出的蛋白组 ID (如 P06537, 直接回车跳过): ").strip()
        if protein:
            export_protein_spectra(
                pepxml=res["pepXML"],
                mgf_dir=out,
                protein=protein,
                out_dir=out,
                pdv_jar=PDV_JAR,
            )

    print("\n现在可在 PDV 中打开:")
    print(f"  Identification file: {res['pepXML']}")
    print(f"  Spectrum file:       {out / '<raw>.mgf'}")


if __name__ == "__main__":
    main()
