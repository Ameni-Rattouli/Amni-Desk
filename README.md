# Amni Desk v0.2 — assistante vocale multilingue (Windows)

Dites « bonjour, ouvre YouTube » (en français, arabe, anglais…) et YouTube s'ouvre.

## Lancer (le plus simple)
1. Installer **Python 3.11, 3.12 ou 3.13** depuis python.org (cocher **« Add python.exe to PATH »**).
2. Double-cliquer sur **`LANCER.bat`**.
   - Au premier lancement : création de l'environnement et installation (quelques minutes, Internet requis).
   - Ensuite l'application s'ouvre directement.
3. Au premier usage de la voix, le modèle de reconnaissance (≈ 460 Mo pour « small ») est téléchargé une fois, puis tout fonctionne en local.

### Ou à la main (PowerShell, dans ce dossier)
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Utilisation
- Cliquer sur 🎙, parler, s'arrêter : l'écoute s'arrête toute seule après ~1 s de silence (ou recliquer sur 🎙).
- Ou écrire la commande dans la barre et appuyer sur Entrée.

Exemples (dans n'importe quelle langue prise en charge) :

| Langue | Exemples |
|---|---|
| Français | « ouvre YouTube », « cherche des recettes sur Google », « ouvre la calculatrice » |
| English | « open Gmail », « search for lofi music on YouTube » |
| العربية | « افتح يوتيوب », « ابحث عن قطط في يوتيوب », « حل جوجل » |
| Español / Deutsch / Italiano | « abre YouTube », « Öffne YouTube », « apri Gmail » |

Une salutation seule (« bonjour », « hello », « السلام عليكم ») reçoit une réponse.

## Paramètres (menu « Paramètres »)
- **Confirmation avant action** : désactivée par défaut ; à activer si vous voulez un « Oui/Non » à chaque fois.
- **Langue** : « Automatique » détecte la langue tout seul. « Automatique — fr/ar/en » évite les erreurs de détection si vous ne parlez que ces trois langues.
- **Modèle** : `small` (recommandé), `base` si l'ordinateur est lent, `medium` pour plus de précision.

## Sécurité
Le texte dit ou écrit n'est jamais exécuté. Il sert seulement à choisir parmi des actions prévues à l'avance
(sites web et applications listés dans `core/command_router.py` et `core/actions.py`). Impossible d'envoyer
un e-mail, de supprimer un fichier ou de lancer une commande système.

## Si ça ne marche pas
- **« Microphone inaccessible »** : Windows > Paramètres > Confidentialité et sécurité > Microphone, activer l'accès
  et « Autoriser les applications de bureau ».
- **« Impossible de charger le modèle »** : vérifier la connexion Internet (premier lancement seulement).
- **Transcription lente** : choisir le modèle `base` dans Paramètres.
- **Mots mal compris** : choisir « Automatique — fr/ar/en » et parler près du micro.
- **Erreur au lancement** : supprimer le dossier `.venv` et relancer `LANCER.bat`.

## Ajouter un site ou une application
Dans `amni_desk/core/command_router.py`, ajouter une ligne `Site(...)` (ou `App(...)`) avec ses noms dans chaque langue.
Pour une application, ajouter aussi sa commande fixe dans `actions.py`.
Tester : `python -m unittest discover -s tests -v`

## Structure
```text
main.py                     point d'entrée
LANCER.bat                  installation + lancement en un clic
amni_desk/app.py            fenêtre principale
amni_desk/core/command_router.py   compréhension des commandes (multilingue)
amni_desk/core/actions.py          exécution des actions autorisées
amni_desk/core/voice.py            micro + transcription (Faster-Whisper)
amni_desk/core/storage.py          réglages et historique (~/.amni_desk)
tests/test_router.py        tests automatiques
```
