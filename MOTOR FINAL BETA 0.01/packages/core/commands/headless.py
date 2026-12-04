from __future__ import annotations

import json
from typing import Any

import numpy as np
from PIL import Image

from packages.core.commands.registry import CommandContext, CommandResult, CommandSpec, command_registry
from packages.core.services.ink_library_service import InkLibraryService
from packages.image.io import load_image
from packages.skills.fav8_plus.adapters import result_to_channel_infos
from packages.skills.fav8_plus.engine import Fav8Engine
from packages.skills.fav8_plus.models import Fav8Config, VALID_MODES


def _register() -> None:
    command_registry.register(
        CommandSpec(
            command_id="project.open",
            description="Abre imagem e retorna metadados (headless).",
            params_schema={
                "type": "object",
                "required": ["path"],
                "properties": {"path": {"type": "string"}},
            },
        ),
        _cmd_project_open,
    )
    command_registry.register(
        CommandSpec(
            command_id="separation.run",
            description="Executa FAV8+ e grava chapas PNG + manifest no write_root.",
            params_schema={
                "type": "object",
                "required": ["input"],
                "properties": {
                    "input": {"type": "string"},
                    "mode": {"type": "string", "default": "auto"},
                    "output_dir": {"type": "string", "default": "separation_out"},
                },
            },
        ),
        _cmd_separation_run,
    )
    command_registry.register(
        CommandSpec(
            command_id="doc.inspect",
            description="Lista comandos registrados (meta).",
            params_schema={"type": "object", "properties": {}},
        ),
        _cmd_doc_inspect,
    )


def _cmd_project_open(context: CommandContext, params: dict[str, Any]) -> CommandResult:
    path = context.resolve_read(params["path"])
    doc = load_image(str(path))
    return CommandResult(
        ok=True,
        messages=[f"Imagem carregada: {doc.width}x{doc.height}"],
        data={
            "document_id": doc.id,
            "path": str(path),
            "width": doc.width,
            "height": doc.height,
            "dpi": doc.dpi,
        },
    )


def _cmd_separation_run(context: CommandContext, params: dict[str, Any]) -> CommandResult:
    input_path = context.resolve_read(params["input"])
    mode_raw = str(params.get("mode", "auto"))
    if mode_raw not in VALID_MODES:
        mode_raw = "auto"
    output_name = str(params.get("output_dir", "separation_out"))
    out_dir = context.resolve_write(output_name)
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = load_image(str(input_path))
    library = InkLibraryService().load()
    config = Fav8Config(mode=mode_raw, ink_library_snapshot=library)  # type: ignore[arg-type]
    result = Fav8Engine(config).separate(doc.pil_image)
    channels = result_to_channel_infos(result)

    channel_dir = out_dir / "channels"
    channel_dir.mkdir(exist_ok=True)
    for plate in result.plates:
        mask = np.asarray(plate.mask, dtype=np.float32)
        values = (np.clip(mask, 0, 1) * 255).astype(np.uint8)
        safe_id = (
            plate.id.replace(":", "_").replace("/", "_").replace("\\", "_")
        )
        Image.fromarray(values, mode="L").save(channel_dir / f"{safe_id}.png")

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(result.manifest.to_dict(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return CommandResult(
        ok=True,
        messages=[f"Separação concluída: {len(channels)} canal(is) em {out_dir}"],
        data={
            "output_dir": str(out_dir),
            "channel_count": len(channels),
            "manifest_path": str(manifest_path),
            "engine": "fav8_plus",
        },
    )


def _cmd_doc_inspect(_context: CommandContext, _params: dict[str, Any]) -> CommandResult:
    return CommandResult(
        ok=True,
        messages=["Registry SPB"],
        data={"commands": command_registry.list_commands()},
    )


_register()
