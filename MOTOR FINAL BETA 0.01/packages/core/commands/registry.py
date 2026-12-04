from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

Handler = Callable[["CommandContext", dict[str, Any]], "CommandResult"]


@dataclass(slots=True)
class CommandContext:
    read_root: Path | None = None
    write_root: Path | None = None

    def resolve_read(self, path: str | Path) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute() and self.read_root is not None:
            candidate = self.read_root / candidate
        resolved = candidate.resolve()
        if self.read_root is not None:
            root = self.read_root.resolve()
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                if resolved != root:
                    raise PermissionError(f"Caminho fora do read_root: {resolved}") from exc
        return resolved

    def resolve_write(self, path: str | Path) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute() and self.write_root is not None:
            candidate = self.write_root / candidate
        resolved = candidate.resolve()
        if self.write_root is not None:
            root = self.write_root.resolve()
            root.mkdir(parents=True, exist_ok=True)
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                if resolved != root:
                    raise PermissionError(f"Caminho fora do write_root: {resolved}") from exc
        return resolved


@dataclass(slots=True)
class CommandResult:
    ok: bool
    messages: list[str] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class CommandSpec:
    command_id: str
    description: str
    params_schema: dict[str, Any] = field(default_factory=dict)


class CommandRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}
        self._specs: dict[str, CommandSpec] = {}

    def register(self, spec: CommandSpec, handler: Handler) -> None:
        if spec.command_id in self._handlers:
            raise ValueError(f"Comando duplicado: {spec.command_id}")
        self._handlers[spec.command_id] = handler
        self._specs[spec.command_id] = spec

    def list_commands(self) -> list[dict[str, Any]]:
        return [
            {
                "command_id": spec.command_id,
                "description": spec.description,
                "params_schema": spec.params_schema,
            }
            for spec in sorted(self._specs.values(), key=lambda s: s.command_id)
        ]

    def run(self, command_id: str, params: dict[str, Any], context: CommandContext) -> CommandResult:
        handler = self._handlers.get(command_id)
        if handler is None:
            return CommandResult(ok=False, messages=[f"Comando desconhecido: {command_id}"])
        try:
            return handler(context, params)
        except PermissionError as exc:
            return CommandResult(ok=False, messages=[str(exc)])
        except Exception as exc:
            return CommandResult(ok=False, messages=[f"Erro ao executar {command_id}: {exc}"])


command_registry = CommandRegistry()
