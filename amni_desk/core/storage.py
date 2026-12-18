"""Réglages et historique sauvegardés dans le dossier personnel (~/.amni_desk)."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

APP_DIR = Path.home() / '.amni_desk'


def _read(path: Path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _write(path: Path, data) -> None:
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError:
        pass  # dossier non accessible : on continue sans sauvegarder


@dataclass
class Settings:
    confirm_actions: bool = False   # demander « Oui/Non » avant chaque action
    language_mode: str = 'auto'     # auto | auto-fr-ar-en | fr | ar | en
    model: str = 'small'            # tiny | base | small | medium

    PATH = APP_DIR / 'settings.json'

    @classmethod
    def load(cls) -> 'Settings':
        data = _read(cls.PATH)
        if not isinstance(data, dict):
            return cls()
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__ and k != 'PATH'}
        return cls(**known)

    def save(self) -> None:
        _write(self.PATH, asdict(self))


@dataclass
class History:
    items: list[dict] = field(default_factory=list)

    PATH = APP_DIR / 'history.json'

    @classmethod
    def load(cls) -> 'History':
        data = _read(cls.PATH)
        return cls(items=data if isinstance(data, list) else [])

    def add(self, goal: str, status: str) -> None:
        self.items.append({'goal': goal, 'time': datetime.now().strftime('%Y-%m-%d %H:%M'),
                           'status': status})
        self.items = self.items[-300:]
        _write(self.PATH, self.items)

    def today(self) -> list[dict]:
        prefix = datetime.now().strftime('%Y-%m-%d')
        return [i for i in self.items if i['time'].startswith(prefix)]

    def clear(self) -> None:
        self.items = []
        _write(self.PATH, self.items)
