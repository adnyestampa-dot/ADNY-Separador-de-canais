#!/usr/bin/env python3
"""MOTOR FINAL BETA 0.01 — separa uma arte em 9 chapas spot estilo Separation Studio 4.

Uso:
  python separar.py arte.png                 -> arte_separations.psd ao lado da arte
  python separar.py arte.png saida.psd
  python separar.py arte.png --modo-antigo   -> FAV8 adaptativo (camiseta clara)
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def main() -> int:
    parser = argparse.ArgumentParser(description="MOTOR FINAL BETA 0.01")
    parser.add_argument("imagem")
    parser.add_argument("saida", nargs="?")
    parser.add_argument("--modo-antigo", action="store_true", help="desliga o Simulated Process SS4")
    args = parser.parse_args()

    from PIL import Image

    from packages.image.psd_spot_export import (
        PSD_GARMENT_CHANNEL_NAME,
        export_spot_psd,
        psd_channel_name,
    )
    from packages.skills.fav8_plus import ENGINE_VERSION, Fav8Config, Fav8Engine, SimProcessConfig
    from packages.skills.fav8_plus.adapters import result_to_channel_infos

    Image.MAX_IMAGE_PIXELS = None
    src = Path(args.imagem)
    out = Path(args.saida) if args.saida else src.with_name(f"{src.stem}_separations.psd")
    image = Image.open(src)
    image.load()

    print(f"{ENGINE_VERSION}: separando {src.name} ({image.width}x{image.height})…")
    t0 = time.perf_counter()
    config = Fav8Config(sim_process=SimProcessConfig(enabled=not args.modo_antigo))
    result = Fav8Engine(config).separate(image)
    channels = result_to_channel_infos(result)
    for ch in channels:
        ch.name = ch.export_name or ch.name
    # RGB do PSD = arte original; 1º canal spot = Camiseta preta; chapas com nomes de entrega.
    export_spot_psd(channels, out, composite=image)
    names = [PSD_GARMENT_CHANNEL_NAME, *(psd_channel_name(ch) for ch in channels)]
    print(f"{len(names)} canais spot em {time.perf_counter() - t0:.1f}s: {', '.join(names)}")
    print(f"PSD salvo: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
