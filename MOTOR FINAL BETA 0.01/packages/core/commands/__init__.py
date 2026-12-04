from packages.core.commands.registry import (
    CommandContext,
    CommandRegistry,
    CommandResult,
    command_registry,
)

import packages.core.commands.headless as _headless  # noqa: F401 — registra comandos

__all__ = [
    "CommandContext",
    "CommandRegistry",
    "CommandResult",
    "command_registry",
]
