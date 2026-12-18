# 🤖 Amni Desk
### Your multilingual desktop assistant — no external APIs required.

<p align="center">
  <strong>Voice & Text Interaction · Local Speech Recognition · Rule-Based NLP · Windows Automation</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-blue?logo=python" />
  <img src="https://img.shields.io/badge/Interface-PySide6-41CD52?logo=qt" />
  <img src="https://img.shields.io/badge/Speech-Faster--Whisper-orange" />
  <img src="https://img.shields.io/badge/External%20APIs-Not%20Required-success" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows" />
</p>


## ✨ Overview

**Amni Desk** is a multilingual desktop assistant developed in Python. It allows users to interact with their computer through voice or text commands.

The application combines local speech recognition using **Faster-Whisper** with a rule-based Natural Language Processing (NLP) system to interpret commands and execute predefined actions, such as opening websites and launching Windows applications.

Amni Desk works without relying on external APIs or cloud-based AI services for its command-processing pipeline.

 
## 🎬 Demo

[https://github.com/user-attachments/assets/REMPLACE-PAR-TON-LIEN](https://github.com/Ameni-Rattouli/Amni-Desk/issues/1#issue-7105141253)

*Video demonstration of Amni Desk — Voice and Text Interaction.*


## 🚀 Key Features

- **Voice Interaction:** Give commands using your microphone.
- **Text Interaction:** Enter commands directly through the application.
- **Multilingual Recognition:** Recognize supported spoken languages using Faster-Whisper.
- **Local Speech Recognition:** Process audio locally without an external speech API.
- **Rule-Based NLP:** Normalize and interpret commands using predefined linguistic rules and aliases.
- **Windows Application Launching:** Open supported applications such as Notepad, Calculator, Paint and File Explorer.
- **Website Navigation:** Open supported websites and perform predefined web searches.
- **Task History:** Keep track of recent interactions.
- **Background Processing:** Run voice processing in a separate thread to keep the interface responsive.

## 🧠 How It Works

Amni Desk combines speech recognition, command interpretation and action execution.

```mermaid
flowchart TB
    U(["👤 USER"])

    U --> V["🎤 VOICE"]
    U --> T["⌨️ TEXT"]

    V --> SD["SoundDevice"]
    SD --> NP["NumPy<br/>Audio Processing"]
    NP --> FW["Faster-Whisper"]

    FW --> CR["Command Router"]
    T --> CR

    CR --> NLP["Rule-Based NLP"]
    NLP --> PA["Proposed Action"]
    PA --> AE["Action Executor"]

    AE --> WA["Windows Apps"]
    AE --> WB["Websites"]

    WA --> UI["User Interface"]
    WB --> UI
    UI --> JH[("JSON History")]

    classDef user fill:#fff3df,stroke:#e89b32,color:#7c4600,stroke-width:2px
    classDef voice fill:#e0f2fe,stroke:#0284c7,color:#075985,stroke-width:2px
    classDef text fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:2px
    classDef process fill:#fff7ed,stroke:#ea580c,color:#9a3412,stroke-width:2px
    classDef action fill:#f3e8ff,stroke:#9333ea,color:#6b21a8,stroke-width:2px
    classDef output fill:#dcfce7,stroke:#16a34a,color:#166534,stroke-width:2px

    class U user
    class V,SD,NP,FW voice
    class T text
    class CR,NLP,PA process
    class AE action
    class WA,WB,UI,JH output
```


## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| PySide6 | Desktop graphical interface |
| Faster-Whisper | Speech-to-text recognition |
| Whisper | Pretrained speech recognition model |
| CTranslate2 | Optimized local model inference |
| SoundDevice | Microphone audio capture |
| NumPy | Audio signal processing |
| Rule-Based NLP | Command normalization and interpretation |
| JSON | Settings and interaction history |
| QThread | Background voice processing |
| Webbrowser | Opening websites |
| Subprocess / OS | Launching supported Windows applications |

## 🏗️ Project Structure

```text
Amni-Desk/
│
├── amni_desk/
│   ├── app.py
│   │
│   └── core/
│       ├── voice.py
│       ├── command_router.py
│       ├── actions.py
│       └── storage.py
│
├── tests/
│   └── test_router.py
│
├── assets/
│   ├── screenshots/
│   └── demo/
│
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Ameni-Rattouli/Amni-Desk.git
cd Amni-Desk
```

### 2. Create a virtual environment

```bash
py -3.13 -m venv .venv
```

### 3. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Run the application

```bash
python main.py
```

**Note:** Faster-Whisper downloads the selected speech recognition model when it is first needed. The initial download requires an internet connection. Speech recognition and command processing then run locally.

## 🔐 Privacy & API Independence

Amni Desk does not require an external API key for its current speech recognition and command interpretation pipeline.

- Audio transcription is performed locally using Faster-Whisper.
- Command interpretation uses predefined rules and dictionaries.
- Supported actions are executed through local Windows and browser interfaces.
- Settings and interaction history are stored locally in JSON files.

## 🧪 Testing

The project includes unit tests for command interpretation.

Run the tests with:

```bash
python -m pytest tests/
```

## 🎯 Project Objectives

Amni Desk was developed to explore the integration of:

- Speech recognition and audio processing.
- Multilingual command understanding.
- Rule-based Natural Language Processing.
- Desktop application development.
- Windows task execution.



**Ameni Rattouli**

Master's Student in Data Science and Software Development.


<p align="center">
  <strong>Amni Desk — Making desktop interaction simpler through voice and text.</strong>
</p>
