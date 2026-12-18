import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from amni_desk.core.command_router import interpret  # noqa: E402


def target(text):
    action = interpret(text)
    return (action.kind, action.target) if action else None


class RouterTests(unittest.TestCase):
    def test_open_site_many_languages(self):
        cases = {
            'ouvre YouTube': 'https://www.youtube.com',
            "Ouvre-moi Youtube s'il te plaît": 'https://www.youtube.com',
            'bonjour, ouvre YouTube': 'https://www.youtube.com',
            'open YouTube': 'https://www.youtube.com',
            'افتح يوتيوب': 'https://www.youtube.com',
            'حل يوتيوب': 'https://www.youtube.com',          # dialecte tunisien
            'abre YouTube': 'https://www.youtube.com',
            'Öffne YouTube': 'https://www.youtube.com',
            'apri youtube': 'https://www.youtube.com',
            'lance you tube': 'https://www.youtube.com',
            'va sur Gmail': 'https://mail.google.com',
            'ouvre mes mails': 'https://mail.google.com',
            'ouvre google': 'https://www.google.com',
            'open google maps': 'https://www.google.com/maps',
            'افتح جوجل': 'https://www.google.com',
        }
        for text, url in cases.items():
            with self.subTest(text=text):
                self.assertEqual(target(text), ('url', url))

    def test_search(self):
        self.assertEqual(target('cherche des vidéos de chats sur YouTube'),
                         ('url', 'https://www.youtube.com/results?search_query=vid%C3%A9os+chats'))
        self.assertEqual(target('search for lofi music on YouTube'),
                         ('url', 'https://www.youtube.com/results?search_query=lofi+music'))
        self.assertEqual(target('cherche recette couscous'),
                         ('url', 'https://www.google.com/search?q=recette+couscous'))
        kind, url = target('ابحث عن قطط في يوتيوب')
        self.assertEqual(kind, 'url')
        self.assertTrue(url.startswith('https://www.youtube.com/results?search_query='))
        self.assertEqual(target('joue Fairuz sur YouTube'),
                         ('url', 'https://www.youtube.com/results?search_query=Fairuz'))

    def test_apps(self):
        self.assertEqual(target('ouvre la calculatrice'), ('app', 'calculator'))
        self.assertEqual(target('open notepad'), ('app', 'notepad'))
        self.assertEqual(target('افتح الحاسبة'), ('app', 'calculator'))
        self.assertEqual(target('ouvre le bloc-notes'), ('app', 'notepad'))

    def test_greeting_only(self):
        for text in ('bonjour', 'Hello', 'السلام عليكم', 'hola', 'ciao'):
            with self.subTest(text=text):
                action = interpret(text)
                self.assertIsNotNone(action)
                self.assertEqual(action.kind, 'reply')

    def test_not_understood_or_unsafe(self):
        for text in ('', '   ', 'quelle heure est-il', 'youtube est génial',
                     'supprime tous mes fichiers', 'format c:', 'ouvre cmd',
                     "ouvre https://site-malveillant.example"):
            with self.subTest(text=text):
                self.assertIsNone(interpret(text))

    def test_never_returns_user_text_as_command(self):
        action = interpret('ouvre youtube & del /s /q C:\\')
        self.assertEqual(action.target, 'https://www.youtube.com')


if __name__ == '__main__':
    unittest.main()
