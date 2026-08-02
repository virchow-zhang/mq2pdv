# -*- coding: utf-8 -*-
"""mq2pdv 命令行入口.

用法示例:
  python -m mq2pdv convert /path/to/MaxQuant/combined/txt -o outdir
  python -m mq2pdv export outdir/pdv_mq.pep.xml outdir P06537 -j /path/to/PDV.jar
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="mq2pdv",
        description="MaxQuant (2.7+ DIA) 结果 -> PDV 可视化桥接",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    # convert
    p_conv = sub.add_parser("convert", help="MaxQuant evidence.txt -> pepXML + MGF")
    p_conv.add_argument("evidence", help="evidence.txt 路径 或 combined/txt 目录")
    p_conv.add_argument("-o", "--out", default="mq2pdv_out",
                        help="输出目录 (默认 mq2pdv_out)")
    p_conv.add_argument("--raw", default=None, help="仅处理指定 raw")
    p_conv.add_argument("--raw-dir", default=None,
                        help=".raw 文件目录 (供 MGF 提取, 可选)")
    p_conv.add_argument("--mgf-dir", default=None,
                        help="复用已有 MGF 目录 (不重新提取)")
    p_conv.add_argument("--skip-mgf", action="store_true",
                        help="只生成 pepXML")

    # export
    p_exp = sub.add_parser("export", help="用 PDV 批量导出蛋白谱图")
    p_exp.add_argument("pepxml", help="convert 生成的 pepXML")
    p_exp.add_argument("mgf_dir", help="MGF 所在目录")
    p_exp.add_argument("protein", help="蛋白组 ID (如 P06537)")
    p_exp.add_argument("-o", "--out", default=".",
                        help="输出目录")
    p_exp.add_argument("-j", "--pdv-jar", default=r"D:\Program Files\PDV-2.6.0\PDV-2.6.0.jar",
                       help="PDV jar 路径")
    p_exp.add_argument("--fmt", default="png,tiff",
                       help="输出格式, 逗号分隔 (默认 png,tiff)")

    # open
    p_open = sub.add_parser("open", help="启动 PDV GUI")
    p_open.add_argument("-j", "--pdv-jar", default=r"D:\Program Files\PDV-2.6.0\PDV-2.6.0.jar",
                        help="PDV jar 路径")

    args = ap.parse_args(argv)

    if args.cmd == "convert":
        from .converter import convert_evidence, convert_maxquant_dir
        src = Path(args.evidence)
        out = Path(args.out)
        kwargs = dict(
            raw_filter=args.raw,
            raw_dir=Path(args.raw_dir) if args.raw_dir else None,
            mgf_dir=Path(args.mgf_dir) if args.mgf_dir else None,
            skip_mgf=args.skip_mgf,
        )
        if src.is_dir():
            res = convert_maxquant_dir(src, out, **kwargs)
        else:
            res = convert_evidence(src, out, **kwargs)
        print(f"pepXML: {res['pepXML']} ({res['n_psm']} PSM)")
        for rf, (p, n) in res["mgf"].items():
            print(f"  MGF: {p} ({n} spectra)")
        print("完成. 现在可用 PDV 打开, 或运行: python -m mq2pdv export ...")

    elif args.cmd == "export":
        from .pdv import export_protein_spectra
        export_protein_spectra(
            Path(args.pepxml), Path(args.mgf_dir), args.protein,
            Path(args.out), args.pdv_jar,
            fmts=tuple(f.strip() for f in args.fmt.split(",")),
        )

    elif args.cmd == "open":
        from .pdv import open_pdv
        open_pdv(args.pdv_jar)

    return 0


if __name__ == "__main__":
    sys.exit(main())
