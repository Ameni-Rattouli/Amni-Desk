"""Capture micro + transcription locale multilingue (Faster-Whisper).

Améliorations par rapport à la v0.1 :
- la langue est détectée automatiquement (plus de language='fr' en dur) ;
- l'enregistrement s'arrête tout seul quand vous arrêtez de parler ;
- le modèle est chargé une seule fois (et pré-chargé au démarrage).
"""
from __future__ import annotations

import importlib.util
import threading
from typing import Callable

SAMPLE_RATE = 16000
HOTWORDS = 'YouTube Gmail Google'      # aide Whisper à bien écrire ces noms
BLOCK_SECONDS = 0.1


class VoiceUnavailable(RuntimeError):
    """La voix ne peut pas fonctionner (dépendance, micro ou modèle manquant)."""


def is_available() -> bool:
    return all(importlib.util.find_spec(m) for m in ('numpy', 'sounddevice', 'faster_whisper'))


def parse_language_mode(mode: str) -> tuple[str | None, tuple[str, ...]]:
    """'auto' -> (None, ()) ; 'auto-fr-ar-en' -> (None, ('fr','ar','en')) ; 'fr' -> ('fr', ())."""
    if mode == 'auto':
        return None, ()
    if mode.startswith('auto-'):
        return None, tuple(mode.split('-')[1:])
    return mode, ()


# --------------------------------------------------------------------------
# Enregistrement
# --------------------------------------------------------------------------
def record_until_silence(max_seconds: float = 15.0, wait_for_speech: float = 6.0,
                         silence_after: float = 1.0,
                         should_stop: Callable[[], bool] | None = None):
    """Enregistre jusqu'à ce que la personne se taise. Retourne un tableau numpy,
    ou None si aucune parole n'a été entendue."""
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError as exc:
        raise VoiceUnavailable(
            'Dépendances vocales manquantes. Lancez : pip install -r requirements.txt') from exc
    except OSError as exc:
        raise VoiceUnavailable(f'Bibliothèque audio (PortAudio) introuvable : {exc}') from exc

    block = int(SAMPLE_RATE * BLOCK_SECONDS)
    calibration_blocks = 3
    frames, noise = [], []
    speech = False
    silent_blocks = 0
    max_blocks = int(max_seconds / BLOCK_SECONDS)
    wait_blocks = int(wait_for_speech / BLOCK_SECONDS)
    end_blocks = int(silence_after / BLOCK_SECONDS)

    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='float32',
                            blocksize=block) as stream:
            for i in range(max_blocks):
                if should_stop and should_stop():
                    break
                data, _overflowed = stream.read(block)
                chunk = data[:, 0]
                frames.append(chunk)
                level = float(np.sqrt(np.mean(chunk ** 2)))

                if i < calibration_blocks:            # mesure du bruit ambiant
                    noise.append(level)
                    continue
                threshold = max(0.01, min(3 * (sum(noise) / len(noise)), 0.05))
                if level > threshold:
                    speech, silent_blocks = True, 0
                elif speech:
                    silent_blocks += 1
                    if silent_blocks >= end_blocks:   # fin de phrase
                        break
                elif i > wait_blocks:                 # personne ne parle
                    break
    except sd.PortAudioError as exc:
        raise VoiceUnavailable(
            "Microphone inaccessible. Vérifiez Windows > Paramètres > Confidentialité > "
            f'Microphone (autoriser les applications de bureau). Détail : {exc}') from exc

    if not speech:
        return None
    return np.concatenate(frames)


# --------------------------------------------------------------------------
# Transcription
# --------------------------------------------------------------------------
class Transcriber:
    def __init__(self) -> None:
        self._model = None
        self._name: str | None = None
        self._lock = threading.Lock()

    def is_loaded(self, name: str) -> bool:
        return self._model is not None and self._name == name

    def load(self, name: str):
        with self._lock:
            if self.is_loaded(name):
                return self._model
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise VoiceUnavailable(
                    'Faster-Whisper manquant. Lancez : pip install -r requirements.txt') from exc
            try:
                self._model = WhisperModel(name, device='cpu', compute_type='int8')
            except Exception as exc:  # téléchargement impossible, disque plein, etc.
                raise VoiceUnavailable(
                    f"Impossible de charger le modèle vocal « {name} » "
                    f"(connexion Internet requise au premier lancement). Détail : {exc}") from exc
            self._name = name
            return self._model

    def preload(self, name: str) -> None:
        """Charge le modèle en arrière-plan ; les erreurs seront signalées à l'usage."""
        def _job():
            try:
                self.load(name)
            except Exception:
                pass
        threading.Thread(target=_job, daemon=True).start()

    def transcribe(self, audio, model_name: str = 'small',
                   language_mode: str = 'auto') -> tuple[str, str]:
        """Retourne (texte, langue détectée)."""
        model = self.load(model_name)
        language, preferred = parse_language_mode(language_mode)
        options = dict(beam_size=5, vad_filter=True, condition_on_previous_text=False,
                       hotwords=HOTWORDS)

        def run(lang):
            segments, info = model.transcribe(audio, language=lang, **options)
            return ' '.join(s.text.strip() for s in segments).strip(), info

        text, info = run(language)
        # Mode « auto limité » : si la langue détectée n'est pas dans la liste choisie,
        # on relance avec la plus probable parmi celles-ci.
        if language is None and preferred and info.language not in preferred:
            probs = dict(info.all_language_probs or [])
            best = max(preferred, key=lambda lang: probs.get(lang, 0.0))
            text, info = run(best)
        return text, info.language


transcriber = Transcriber()
