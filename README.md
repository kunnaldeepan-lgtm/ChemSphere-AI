# ChemSphere AI

A local science-learning assistant built with Flask, Ollama (`qwen3:1.7b`), browser speech APIs, and 3Dmol.js/PubChem.

## Features
- Chat-style science tutor. Press **Enter** to send; **Shift + Enter** adds a new line.
- Automatic spoken answers and spoken lesson steps (enabled by default), with replay/stop controls and an Auto Voice setting in the sidebar.
- Chat-style microphone recording: tap once to start and tap again to finish; the captured question is submitted automatically.
- Interactive 3D molecule explorer. Enter a molecule name and press Enter to load it; rotate and zoom the model and open it full-screen.
- Dark interface with an optional light theme.
- Creator credit: Deepan Kunnal · Class 11 Student.

## Requirements
- Python 3.10+
- Ollama installed and running
- Model: `qwen3:1.7b`
- Google Chrome recommended for speech recognition and speech synthesis
- Internet access for 3Dmol.js and PubChem molecule lookup

## Windows setup
1. Open this folder in VS Code. The homepage file `index.html` is directly in this project folder (there is no `static` folder).
2. In the VS Code terminal, run:
   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   py -m pip install -r requirements.txt
   ```
3. Make sure Ollama is installed, then run:
   ```powershell
   ollama pull qwen3:1.7b
   ```
4. Start the app:
   ```powershell
   py app.py
   ```
5. Open `http://127.0.0.1:5000` in Chrome.

Keep Ollama and the Flask server running while using the app.

## Voice permissions and limitations
- Chrome may ask permission to use the microphone. Allow it to record questions.
- Browser speech playback is automatic after the user starts interacting with the page. Some browsers block speech until the first click or key press; this is a browser security restriction.
- Speech recognition support varies by browser and may require an internet connection. Typed questions always remain available.
- The app uses the browser's built-in speech synthesis, not a separate local voice model.

## Hardware note
The local model's response speed depends on CPU, RAM and model load. This project uses a small Qwen model and shorter generation settings, but a response under 30 seconds cannot be guaranteed on every computer.

## Troubleshooting
- If the app says Ollama is not running, open another terminal and run `ollama serve` (if Ollama is not already running in the background).
- If the browser does not ask for microphone permission, open the site permissions for `127.0.0.1` in Chrome and allow Microphone.
- If a molecule has no 3D record, try a common molecule such as water, ethanol, glucose or caffeine.


## Updated conversational build
- Normal conversation and science tutoring share one chat interface.
- Recent messages are sent as context for follow-up questions.
- The 3D molecule library is deferred so it does not block the initial page render.
- Start Ollama, then run `python app.py` from this project folder.
- Open http://127.0.0.1:5000


## Automatic web search + conversational chat

- Social conversation (greetings and casual chat) is routed to the local Ollama model.
- Factual and information questions are routed to web search.
- Search results show extracted page excerpts and clickable source links; they are not rewritten by the local model.
- The search integration uses the `ddgs` Python package (DuckDuckGo search), not Google's official API. Google's official programmable search requires separate API configuration.
- Web search needs an internet connection and may occasionally be rate-limited or blocked by a source website.
- Markdown is rendered as formatted text, and the speech/copy actions remove Markdown markers before use.

Install dependencies:
`python -m pip install -r requirements.txt`

Run:
`python app.py`

Open:
`http://127.0.0.1:5000`


## Root-level homepage layout
- `index.html` is stored beside `app.py` in the project root.
- Flask serves that root-level file directly at `/`.
- The app still requires Ollama running locally with `qwen3:1.7b` for conversational chat.
- This layout change does not make the Flask/Ollama backend run on GitHub Pages. GitHub Pages only hosts static files.
