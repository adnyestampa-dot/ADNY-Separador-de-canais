from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from PIL import Image

from packages.core.models.channel_info import ChannelInfo

logger = logging.getLogger(__name__)

SPOT_SOLIDITY = 100

# Estrutura de entrega do PSD (01/12/2026): RGB = arte original; depois um canal spot
# fixo "Camiseta preta" (preto 0,0,0, 100% de solidez, cobrindo a imagem toda); depois
# as chapas na ordem de prensa, com os nomes abaixo (pela key da tinta).
PSD_GARMENT_CHANNEL_NAME = "Camiseta preta"
PSD_GARMENT_CHANNEL_RGB = (0, 0, 0)
PSD_CHANNEL_NAMES: dict[str, str] = {
    "underbase": "Base branca",
    "red_032": "Vermelho",
    "blue_300": "Azul médio",
    "gold_123": "Amarelo",
    "purple_253": "Rosa/magenta",
    "green_354": "Verde",
    "turquoise_312": "Turquesa",
    "gray_c8": "Cinza",
    "top_white": "Branco brilho",
}


def psd_channel_name(channel: ChannelInfo) -> str:
    """Nome do canal no PSD: nome de entrega pela key da tinta; senão o nome do canal."""
    return PSD_CHANNEL_NAMES.get(channel.key or "", channel.name)


def export_spot_psd(
    channels: list[ChannelInfo],
    path: str | Path,
    *,
    composite: Image.Image | None = None,
    garment_channel: bool = True,
    dpi: tuple[float, float] | None = None,
) -> None:
    """Exporta PSD com canais spot (100% solidez), sem camadas RGB.

    ``composite`` vira os canais RGB (a arte original). Com ``garment_channel`` o
    primeiro canal spot é a "Camiseta preta" cheia. ``dpi`` (ou, na falta dele, o dpi
    gravado no ``composite``) vai para a resolução do PSD: sai o mesmo dpi que entrou.
    """
    if dpi is None and composite is not None:
        dpi = composite.info.get("dpi")
    from psd_tools.constants import AlphaChannelMode, ColorMode, ColorSpaceID, Compression, Resource
    from psd_tools.psd import PSD
    from psd_tools.psd.header import FileHeader
    from psd_tools.psd.image_data import ImageData
    from psd_tools.psd.image_resources import (
        AlphaChannel,
        AlphaIdentifiers,
        AlphaNamesPascal,
        AlphaNamesUnicode,
        DisplayInfo,
        ImageResource,
        ImageResources,
    )
    from psd_tools.psd.layer_and_mask import LayerAndMaskInformation

    export_channels = [ch for ch in channels if ch.mask is not None]
    if not export_channels:
        raise ValueError("Nenhum canal com máscara para exportar.")

    first_mask = export_channels[0].mask
    assert first_mask is not None
    h, w = first_mask.shape[:2]

    if composite is not None:
        rgb_img = composite.convert("RGB").resize((w, h), Image.Resampling.BILINEAR)
    else:
        rgb_img = _compose_rgb_preview(export_channels, (h, w))

    rgb_u8 = np.asarray(rgb_img, dtype=np.uint8)

    spot_names: list[str] = []
    spot_rgbs: list[tuple[int, int, int]] = []
    spot_arrays: list[np.ndarray] = []
    spot_quantization: list[str] = []

    if garment_channel:
        # Canal spot guarda a máscara invertida: 0 = tinta cheia em toda a imagem.
        spot_names.append(PSD_GARMENT_CHANNEL_NAME)
        spot_rgbs.append(PSD_GARMENT_CHANNEL_RGB)
        spot_arrays.append(np.zeros((h, w), dtype=np.float32))
        spot_quantization.append("truncate")

    for ch in export_channels:
        mask = ch.mask
        assert mask is not None
        if mask.shape[:2] != (h, w):
            mask_img = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), mode="L")
            mask_img = mask_img.resize((w, h), Image.Resampling.BILINEAR)
            mask = np.asarray(mask_img, dtype=np.float32) / 255.0

        # Convenção silk screen / Separation Studio: canal spot armazena máscara invertida.
        spot_arr = 1.0 - np.clip(mask.astype(np.float32), 0.0, 1.0)
        spot_names.append(psd_channel_name(ch))
        spot_rgbs.append(ch.color_rgb)
        spot_arrays.append(spot_arr)
        if ch.spot_quantization not in {"truncate", "nearest"}:
            raise ValueError(f"Quantização spot inválida: {ch.spot_quantization!r}")
        spot_quantization.append(ch.spot_quantization)

    num_channels = 3 + len(spot_arrays)
    header = FileHeader(
        version=1,
        channels=num_channels,
        height=h,
        width=w,
        depth=8,
        color_mode=ColorMode.RGB,
    )
    psd_record = PSD(header=header)

    channel_bytes = [rgb_u8[..., i].tobytes() for i in range(3)]
    for arr, quantization in zip(spot_arrays, spot_quantization, strict=True):
        values = np.clip(arr, 0, 1) * 255
        if quantization == "nearest":
            values = np.rint(values)
        channel_bytes.append(values.astype(np.uint8).tobytes())

    image_data = ImageData(compression=Compression.RAW)
    image_data.set_data(channel_bytes, header)
    psd_record.image_data = image_data

    resources = ImageResources()
    resources[Resource.ALPHA_NAMES_PASCAL] = ImageResource(
        key=Resource.ALPHA_NAMES_PASCAL, data=AlphaNamesPascal(spot_names)
    )
    # O Photoshop conta o NUL final no tamanho de cada nome Unicode; o psd-tools grava
    # sem ele e o Photoshop cortava a última letra ("Base branc"). Por isso o "\0".
    resources[Resource.ALPHA_NAMES_UNICODE] = ImageResource(
        key=Resource.ALPHA_NAMES_UNICODE,
        data=AlphaNamesUnicode([f"{name}\0" for name in spot_names]),
    )
    resources[Resource.ALPHA_IDENTIFIERS] = ImageResource(
        key=Resource.ALPHA_IDENTIFIERS,
        data=AlphaIdentifiers(list(range(1, len(spot_names) + 1))),
    )

    alpha_channels = []
    for rgb_ref in spot_rgbs:
        r, g, b = [int(v) * 257 for v in rgb_ref]
        alpha_channels.append(
            AlphaChannel(
                ColorSpaceID.RGB,
                r,
                g,
                b,
                0,
                SPOT_SOLIDITY,
                AlphaChannelMode.SPOT,
            )
        )
    resources[Resource.DISPLAY_INFO] = ImageResource(
        key=Resource.DISPLAY_INFO,
        data=DisplayInfo(alpha_channels=alpha_channels),
    )
    resolution = _resolution_info(dpi)
    if resolution is not None:
        resources[Resource.RESOLUTION_INFO] = ImageResource(
            key=Resource.RESOLUTION_INFO, data=resolution
        )
    psd_record.image_resources = resources
    psd_record.layer_and_mask_information = LayerAndMaskInformation()

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fp:
        psd_record.write(fp)
    logger.info("PSD spot exportado: %s (%d canais)", path, len(spot_names))


def _resolution_info(dpi):
    """Resolução do PSD (pixels por polegada, ponto fixo 16.16) a partir do dpi da arte."""
    if not dpi:
        return None
    try:
        values = [float(v) for v in (dpi if isinstance(dpi, (tuple, list)) else (dpi, dpi))][:2]
    except (TypeError, ValueError):
        return None
    if len(values) == 1:
        values.append(values[0])
    # PNG guarda pixels por metro: 300 dpi volta como 299.9994 → arredonda em 0,01.
    values = [round(v, 2) for v in values]
    if not all(0 < v < 30000 for v in values):
        return None
    from psd_tools.psd import image_resources

    info_cls = getattr(image_resources, "ResolutionInfo", None) or image_resources.ResoulutionInfo
    pixels_per_inch, inches = 1, 1
    return info_cls(
        horizontal=int(round(values[0] * 65536)),
        horizontal_unit=pixels_per_inch,
        width_unit=inches,
        vertical=int(round(values[1] * 65536)),
        vertical_unit=pixels_per_inch,
        height_unit=inches,
    )


def _compose_rgb_preview(channels: list[ChannelInfo], shape: tuple[int, int]) -> Image.Image:
    """Preview RGB simples quando não há composite."""
    from packages.image.textile import compose_with_ground

    ground = (20, 20, 20)
    return compose_with_ground(channels, shape, ground)
