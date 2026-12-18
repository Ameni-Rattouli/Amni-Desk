"""Exécution des actions autorisées. Aucune commande libre, aucun shell."""
from __future__ import annotations

import os
import subprocess
import sys
import webbrowser

from .command_router import ProposedAction

# Liste blanche : clé d'application -> commande fixe (jamais construite à partir du texte).
_WINDOWS_APPS: dict[str, list[str]] = {
    'notepad': ['notepad.exe'],
    'calculator': ['calc.exe'],
    'paint': ['mspaint.exe'],
    'explorer': ['explorer.exe'],
}


def execute(action: ProposedAction) -> tuple[bool, str]:
    """Retourne (succès, message pour l'utilisateur)."""
    if action.kind == 'url':
        if webbrowser.open(action.target):
            return True, f'{action.label} : fait ✔'
        return False, "Impossible d'ouvrir le navigateur par défaut."

    if action.kind == 'app':
        if sys.platform != 'win32':
            return False, "L'ouverture d'applications n'est disponible que sous Windows."
        try:
            if action.target == 'settings':
                os.startfile('ms-settings:')  # type: ignore[attr-defined]
            elif action.target in _WINDOWS_APPS:
                subprocess.Popen(_WINDOWS_APPS[action.target])
            else:
                return False, 'Application non autorisée.'
        except OSError as exc:
            return False, f"Échec de l'ouverture : {exc}"
        return True, f'{action.label} : fait ✔'

    if action.kind == 'reply':
        return True, action.reply

    return False, 'Action inconnue.'
