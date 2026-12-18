from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QMainWindow, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from . import __version__
from .core import voice
from .core.actions import execute
from .core.command_router import APPS, SITES, interpret
from .core.storage import History, Settings

ASSET = Path(__file__).parent / 'assets' / 'robot.svg'

LANGUAGE_CHOICES = [
    ('Automatique — toutes les langues', 'auto'),
    ('Automatique — français / arabe / anglais', 'auto-fr-ar-en'),
    ('Français', 'fr'),
    ('العربية', 'ar'),
    ('English', 'en'),
]
MODEL_CHOICES = [
    ('Rapide (tiny) — moins précis', 'tiny'),
    ('Équilibré (base)', 'base'),
    ('Précis (small) — recommandé', 'small'),
    ('Très précis (medium) — lent, 12 Go de RAM conseillés', 'medium'),
]

STYLES = '''
QMainWindow,QWidget{background:#fffefd;color:#252525;font-family:"Segoe UI"}
#sidebar{background:#fff;border-right:1px solid #eee}
#brand{font-size:19px;padding:5px}
QPushButton#nav{background:transparent;border:0;text-align:left;padding:13px 12px;border-radius:10px;font-size:14px}
QPushButton#nav:hover,QPushButton#nav:focus{background:#fff0dc;color:#d65f00}
QPushButton#primary{background:#f47700;color:white;border:0;border-radius:12px;padding:12px 20px;font-weight:600}
QPushButton#mic{background:#f47700;color:white;border:0;border-radius:31px;font-size:22px;min-width:62px;min-height:62px}
QPushButton#mic:disabled{background:#ddd}
QLineEdit{border:0;font-size:15px;padding:12px;background:transparent}
QFrame#card{background:white;border:1px solid #eee9e2;border-radius:15px}
QLabel#muted{color:#777}
QLabel#bubble{background:#fff7ed;border:1px solid #ffe0b4;border-radius:14px;padding:12px 16px;font-size:15px}
QListWidget{border:1px solid #eee;border-radius:12px;padding:10px}
'''

UNKNOWN_MESSAGE = ("Je n'ai pas compris cette commande. Essayez : « ouvre YouTube », "
                   "« cherche des recettes sur Google », « ouvre la calculatrice », "
                   "ou dans une autre langue : « open Gmail », « افتح يوتيوب ».")


# --------------------------------------------------------------------------
# Écoute en arrière-plan (pour ne pas figer la fenêtre)
# --------------------------------------------------------------------------
class VoiceWorker(QThread):
    status = Signal(str)          # 'loading' | 'listening' | 'transcribing'
    heard = Signal(str, str)      # texte, langue détectée
    failed = Signal(str)

    def __init__(self, model_name: str, language_mode: str):
        super().__init__()
        self.model_name = model_name
        self.language_mode = language_mode
        self.stop_early = False   # l'utilisateur a recliqué sur le micro
        self.cancelled = False    # la fenêtre se ferme

    def run(self):
        try:
            if not voice.transcriber.is_loaded(self.model_name):
                self.status.emit('loading')
                voice.transcriber.load(self.model_name)
            if self.cancelled:
                return
            self.status.emit('listening')
            audio = voice.record_until_silence(
                should_stop=lambda: self.stop_early or self.cancelled)
            if self.cancelled:
                return
            if audio is None:
                self.heard.emit('', '')
                return
            self.status.emit('transcribing')
            text, language = voice.transcriber.transcribe(
                audio, self.model_name, self.language_mode)
            if not self.cancelled:
                self.heard.emit(text, language)
        except Exception as exc:  # noqa: BLE001 - on affiche toute erreur à l'utilisateur
            self.failed.emit(str(exc))


# --------------------------------------------------------------------------
# Robot animé
# --------------------------------------------------------------------------
class Robot(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(210, 210)
        self.renderer = QSvgRenderer(str(ASSET))
        self.angle = 0
        self.listening = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def set_listening(self, value: bool):
        self.listening = value
        if value:
            self.timer.start(25)
        else:
            self.timer.stop()
            self.update()

    def _tick(self):
        self.angle = (self.angle + 5) % 360
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = self.rect().center()
        p.setPen(QPen(QColor('#ffe0b4'), 2))
        p.setBrush(QColor('#fff7ed'))
        p.drawEllipse(c, 88, 88)
        if self.listening:
            p.save()
            p.translate(c)
            p.rotate(self.angle)
            p.setPen(QPen(QColor('#f47700'), 4, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(-91, -91, 182, 182)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#ffc52e'))
            p.drawEllipse(0, -95, 12, 12)
            p.restore()
        self.renderer.render(p, QRectF(c.x() - 70, c.y() - 70, 140, 140))


# --------------------------------------------------------------------------
# Fenêtre principale
# --------------------------------------------------------------------------
class MainWindow(QMainWindow):
    PAGES = ['Vue d’ensemble', 'Mes tâches', 'Historique', 'Outils', 'Paramètres']

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Amni Desk')
        self.resize(1180, 760)
        self.setMinimumSize(900, 620)
        self.settings = Settings.load()
        self.history = History.load()
        self.voice_worker: VoiceWorker | None = None
        self.pages: dict[str, QWidget] = {}

        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.stack = QStackedWidget()
        outer.addWidget(self._build_sidebar())
        outer.addWidget(self.stack, 1)

        self._build_overview()
        self._build_list_page('Mes tâches')
        self._build_list_page('Historique', clearable=True)
        self._build_tools()
        self._build_settings()
        self.show_page('Vue d’ensemble')
        self.setStyleSheet(STYLES)

        if voice.is_available():
            QTimer.singleShot(800, lambda: voice.transcriber.preload(self.settings.model))
        else:
            self.say('La voix n’est pas installée : lancez « pip install -r requirements.txt ».')

    # ---- construction -------------------------------------------------
    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName('sidebar')
        side.setFixedWidth(205)
        layout = QVBoxLayout(side)
        layout.setContentsMargins(15, 20, 15, 15)

        logo = QLabel()
        logo.setPixmap(QPixmap(str(ASSET)).scaled(
            82, 82, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)

        brand = QLabel('<b>Amni <span style="color:#f47700">Desk</span></b>'
                       '<br><small>Votre assistante IA</small>')
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setObjectName('brand')
        layout.addWidget(brand)
        layout.addSpacing(28)

        for name in self.PAGES:
            button = QPushButton(name)
            button.setObjectName('nav')
            button.clicked.connect(lambda _checked=False, n=name: self.show_page(n))
            layout.addWidget(button)
        layout.addStretch()

        footer = QLabel(f'AMNI DESK · v{__version__}')
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet('color:#aaa;font-size:10px')
        layout.addWidget(footer)
        return side

    def _page(self, name: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(38, 30, 38, 25)
        self.pages[name] = page
        self.stack.addWidget(page)
        return page, layout

    @staticmethod
    def _title(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet('font-size:28px;font-weight:700')
        return label

    def _build_overview(self):
        _page, v = self._page('Vue d’ensemble')
        v.setSpacing(15)

        eyebrow = QLabel('VOTRE ESPACE PERSONNEL')
        eyebrow.setStyleSheet('color:#999;letter-spacing:2px;font-size:10px')
        v.addWidget(eyebrow)
        title = QLabel('Bonjour !  👋')
        title.setStyleSheet('font-size:36px;font-weight:700')
        v.addWidget(title)
        sub = QLabel('Je suis Amni, votre assistante intelligente.\n'
                     'Parlez-moi dans la langue de votre choix, ou écrivez votre demande…')
        sub.setStyleSheet('font-size:17px;color:#555')
        v.addWidget(sub)

        center = QHBoxLayout()
        self.robot = Robot()
        center.addWidget(self.robot, 1)
        
        v.addLayout(center)

        bar = QFrame()
        bar.setObjectName('card')
        row = QHBoxLayout(bar)
        row.setContentsMargins(10, 8, 12, 8)
        self.mic = QPushButton('🎙')
        self.mic.setObjectName('mic')
        self.mic.setToolTip('Parler (recliquer pour arrêter l’écoute)')
        self.mic.clicked.connect(self.toggle_voice)
        row.addWidget(self.mic)
        self.command = QLineEdit()
        self.command.setPlaceholderText('Parlez à Amni ou écrivez votre demande…')
        self.command.returnPressed.connect(self.submit)
        row.addWidget(self.command, 1)
        send = QPushButton('➤')
        send.setObjectName('primary')
        send.clicked.connect(self.submit)
        row.addWidget(send)
        v.addWidget(bar)

        self.status = QLabel('')
        self.status.setObjectName('muted')
        v.addWidget(self.status)
        self.reply = QLabel('')
        self.reply.setObjectName('bubble')
        self.reply.setWordWrap(True)
        self.reply.hide()
        v.addWidget(self.reply)

        stats = QHBoxLayout()
        self.task_count = self._stat_card('Tâches d’aujourd’hui', '0')
        self.done_count = self._stat_card('Réussies aujourd’hui', '0')
        self.tools_count = self._stat_card('Outils disponibles', str(len(SITES) + len(APPS)))
        for card in (self.task_count, self.done_count, self.tools_count):
            stats.addWidget(card)
        v.addLayout(stats)
        v.addStretch()

    @staticmethod
    def _stat_card(label: str, value: str) -> QFrame:
        frame = QFrame()
        frame.setObjectName('card')
        layout = QVBoxLayout(frame)
        caption = QLabel(label)
        caption.setStyleSheet('color:#666;font-size:13px')
        number = QLabel(value)
        number.setStyleSheet('font-size:30px;font-weight:700')
        layout.addWidget(caption)
        layout.addWidget(number)
        frame.number = number  # type: ignore[attr-defined]
        return frame

    def _build_list_page(self, name: str, clearable: bool = False):
        page, layout = self._page(name)
        layout.addWidget(self._title(name))
        page.listing = QListWidget()  # type: ignore[attr-defined]
        layout.addWidget(page.listing)  # type: ignore[attr-defined]
        if clearable:
            clear = QPushButton('Effacer l’historique')
            clear.setObjectName('primary')
            clear.clicked.connect(self._clear_history)
            layout.addWidget(clear, alignment=Qt.AlignmentFlag.AlignRight)

    def _build_tools(self):
        _page, layout = self._page('Outils')
        layout.addWidget(self._title('Outils disponibles'))
        lines = [f'🌐 {s.name} — « ouvre {s.name} »' + (f', « cherche … sur {s.name} »' if s.search else '')
                 for s in SITES]
        lines += [f'🖥 {a.name} — « ouvre {a.name.lower()} »' for a in APPS]
        for text in lines:
            label = QLabel(text)
            label.setStyleSheet('padding:12px;border:1px solid #eee;border-radius:12px;font-size:14px')
            layout.addWidget(label)
        layout.addStretch()

    def _build_settings(self):
        _page, layout = self._page('Paramètres')
        layout.addWidget(self._title('Paramètres'))

        self.confirm_box = QCheckBox('Demander une confirmation avant chaque action')
        self.confirm_box.setChecked(self.settings.confirm_actions)
        self.confirm_box.toggled.connect(self._save_settings)
        layout.addWidget(self.confirm_box)

        layout.addSpacing(12)
        layout.addWidget(QLabel('Langue de la reconnaissance vocale'))
        self.language_box = QComboBox()
        for text, value in LANGUAGE_CHOICES:
            self.language_box.addItem(text, value)
        self.language_box.setCurrentIndex(max(0, self.language_box.findData(self.settings.language_mode)))
        self.language_box.currentIndexChanged.connect(self._save_settings)
        layout.addWidget(self.language_box)

        layout.addSpacing(12)
        layout.addWidget(QLabel('Modèle de reconnaissance vocale (téléchargé au premier usage)'))
        self.model_box = QComboBox()
        for text, value in MODEL_CHOICES:
            self.model_box.addItem(text, value)
        self.model_box.setCurrentIndex(max(0, self.model_box.findData(self.settings.model)))
        self.model_box.currentIndexChanged.connect(self._save_settings)
        layout.addWidget(self.model_box)

        note = QLabel('Seules des actions prévues à l’avance (sites et applications de la liste) '
                      'peuvent être lancées. Aucune commande libre n’est exécutée.')
        note.setObjectName('muted')
        note.setWordWrap(True)
        layout.addSpacing(16)
        layout.addWidget(note)
        layout.addStretch()

    # ---- navigation / listes -------------------------------------------
    def show_page(self, name: str):
        self.stack.setCurrentWidget(self.pages[name])
        self.refresh_lists()

    def refresh_lists(self):
        def fill(page_name: str, items: list[dict]):
            listing = self.pages[page_name].listing  # type: ignore[attr-defined]
            listing.clear()
            for task in reversed(items):
                listing.addItem(f"{task['goal']}   —   {task['time']}   —   {task['status']}")

        today = self.history.today()
        fill('Mes tâches', today)
        fill('Historique', self.history.items)
        self.task_count.number.setText(str(len(today)))  # type: ignore[attr-defined]
        self.done_count.number.setText(str(sum(t['status'] == 'Terminé' for t in today)))  # type: ignore[attr-defined]

    def _clear_history(self):
        self.history.clear()
        self.refresh_lists()

    def _save_settings(self, *_):
        old_model = self.settings.model
        self.settings.confirm_actions = self.confirm_box.isChecked()
        self.settings.language_mode = self.language_box.currentData()
        self.settings.model = self.model_box.currentData()
        self.settings.save()
        if self.settings.model != old_model and voice.is_available():
            voice.transcriber.preload(self.settings.model)

    # ---- messages ---------------------------------------------------------
    def set_status(self, text: str):
        self.status.setText(text)

    def say(self, text: str):
        self.reply.setText(text)
        self.reply.setVisible(bool(text))

    # ---- commandes ---------------------------------------------------------
    def submit(self):
        text = self.command.text().strip()
        if not text:
            return
        self.command.clear()
        self.handle_text(text)

    def handle_text(self, text: str):
        action = interpret(text)
        if action is None:
            self.say(UNKNOWN_MESSAGE)
            self.history.add(text, 'Non compris')
        elif action.kind == 'reply':
            self.say(action.reply)
            self.history.add(text, 'Terminé')
        else:
            if self.settings.confirm_actions:
                answer = QMessageBox.question(
                    self, 'Confirmation', f'{action.label} ?\n\n{action.target}',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if answer != QMessageBox.StandardButton.Yes:
                    self.history.add(text, 'Annulé')
                    self.refresh_lists()
                    return
            ok, message = execute(action)
            self.say(message)
            self.history.add(text, 'Terminé' if ok else 'Échec')
        self.refresh_lists()

    # ---- voix -----------------------------------------------------------------
    def toggle_voice(self):
        if self.voice_worker and self.voice_worker.isRunning():
            self.voice_worker.stop_early = True       # arrêter l'écoute et transcrire
            return
        if not voice.is_available():
            QMessageBox.warning(self, 'Voix non installée',
                                'Lancez : pip install -r requirements.txt puis relancez Amni Desk.')
            return
        worker = VoiceWorker(self.settings.model, self.settings.language_mode)
        worker.status.connect(self._on_voice_status)
        worker.heard.connect(self._on_heard)
        worker.failed.connect(self._on_voice_error)
        worker.finished.connect(self._on_voice_finished)
        self.voice_worker = worker
        self.say('')
        worker.start()

    def _on_voice_status(self, state: str):
        if state == 'loading':
            self.mic.setEnabled(False)
            self.set_status('Préparation du moteur vocal… (premier lancement : téléchargement)')
        elif state == 'listening':
            self.mic.setEnabled(True)
            self.robot.set_listening(True)
            self.set_status('🎙 Je vous écoute… (cliquez à nouveau pour arrêter)')
        elif state == 'transcribing':
            self.robot.set_listening(False)
            self.set_status('Transcription…')

    def _on_heard(self, text: str, language: str):
        if not text:
            self.set_status('Je n’ai rien entendu. Réessayez.')
            return
        self.set_status(f'Entendu ({language}) : « {text} »')
        self.handle_text(text)

    def _on_voice_error(self, message: str):
        self.set_status('')
        QMessageBox.warning(self, 'Microphone / voix', message)

    def _on_voice_finished(self):
        self.robot.set_listening(False)
        self.mic.setEnabled(True)

    # ---- fermeture ---------------------------------------------------------------
    def closeEvent(self, event):
        if self.voice_worker and self.voice_worker.isRunning():
            self.voice_worker.cancelled = True
            self.voice_worker.wait(3000)
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
