from __future__ import annotations

from PySide6.QtCore import QSettings

from packages.core.models.app_settings import AppSettings


class SettingsService:
    """Persist app settings via QSettings."""

    def __init__(self, settings: AppSettings | None = None) -> None:
        self._settings = settings or AppSettings()
        self._qsettings = QSettings(self._settings.organization, self._settings.app_name)

    def save_window(self, geometry: bytes, state: bytes) -> None:
        self._qsettings.setValue("geometry", geometry)
        self._qsettings.setValue("windowState", state)

    def load_window(self) -> tuple[bytes | None, bytes | None]:
        return (
            self._qsettings.value("geometry"),
            self._qsettings.value("windowState"),
        )

    def add_recent_file(self, path: str) -> None:
        recent = self._qsettings.value("recentFiles", []) or []
        if not isinstance(recent, list):
            recent = []
        if path in recent:
            recent.remove(path)
        recent.insert(0, path)
        self._qsettings.setValue("recentFiles", recent[:10])
