from flask import Flask, request, jsonify, send_from_directory
import os
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:1.7b"

RESPIRATORY_STEPS = [
    {"part":"Nasal cavity","id":"nose","title":"1. Nasal cavity","text":"Air usually enters through the nose. Nasal hairs and mucus help trap dust and other particles. The air is warmed and moistened as it passes through the nasal cavity."},
    {"part":"Pharynx","id":"pharynx","title":"2. Pharynx","text":"The pharynx is a shared passage behind the nasal and oral cavities. It conducts air towards the larynx."},
    {"part":"Larynx","id":"larynx","title":"3. Larynx","text":"The larynx is the voice box. It connects the pharynx to the trachea. The epiglottis helps protect the airway during swallowing."},
    {"part":"Trachea","id":"trachea","title":"4. Trachea","text":"The trachea, or windpipe, carries air towards the chest. C-shaped cartilage rings help keep it from collapsing. Its lining has mucus and cilia that help remove particles."},
    {"part":"Bronchi","id":"bronchi","title":"5. Bronchi","text":"The trachea divides into right and left primary bronchi, one entering each lung. Each bronchus branches into smaller airways."},
    {"part":"Bronchioles","id":"bronchioles","title":"6. Bronchioles","text":"Bronchi branch repeatedly into narrower bronchioles. These small airways distribute air throughout the lungs and lead towards the alveolar regions."},
    {"part":"Alveoli","id":"alveoli","title":"7. Alveoli and gas exchange","text":"Alveoli are tiny, thin-walled air sacs surrounded by blood capillaries. Oxygen diffuses from the air in the alveoli into the blood, while carbon dioxide diffuses from the blood into the alveoli to be breathed out."}
]

SYSTEM_PROMPT = """
You are ChemSphere AI, a friendly conversational assistant and CBSE Class 11 science tutor.
Handle ordinary conversation naturally: greetings, everyday questions, general knowledge,
ideas and writing help. Do not turn every message into a formal lesson.
For Physics, Chemistry and Biology, explain accurately in simple English. When asked to teach
step by step, use clear steps, formulas, examples and exam-friendly wording.
Use the recent conversation supplied to understand follow-up questions.
Reply in plain text, not JSON. Be concise unless the user asks for detail.
Do not reveal private reasoning or hidden thought; provide only the answer.
"""

@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/api/health")
def health():
    return jsonify({"ok": True, "app": "ChemSphere AI"})


def is_conversation_message(question):
    """Route social chat to Ollama; route factual/information questions to web search."""
    q = " ".join(question.lower().strip(" .!?").split())
    exact_chat = {
        "hi", "hello", "hey", "how are you", "how are you doing",
        "good morning", "good afternoon", "good evening",
        "thanks", "thank you", "who are you", "what can you do",
        "good night", "bye", "see you"
    }
    if q in exact_chat:
        return True
    conversational_starts = (
        "tell me a joke", "make me laugh", "let's chat", "lets chat",
        "can we talk", "i feel", "i am feeling", "i'm feeling",
        "i need advice", "help me decide", "write a", "draft a",
        "compose a", "give me ideas", "what do you think about me"
    )
    return q.startswith(conversational_starts)


def clean_page_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg", "form"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    chunks = []
    for node in main.find_all(["h1", "h2", "h3", "p", "li"]):
        text = " ".join(node.get_text(" ", strip=True).split())
        if len(text) >= 45:
            chunks.append(text)
    # Keep useful extracted passages, avoid dumping a whole page.
    unique = []
    seen = set()
    for item in chunks:
        key = item[:140].lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique[:8]


def search_web(query):
    """Search the public web and return attributed excerpts from accessible pages."""
    results = []
    try:
        with DDGS(timeout=25) as ddgs:
            hits = list(ddgs.text(query, max_results=5, backend="bing"))
    except Exception as exc:
        app.logger.warning("Web search provider failed: %s", exc)
        hits = []

    for hit in hits[:5]:
        title = str(hit.get("title") or "Web result").strip()
        url = str(hit.get("href") or hit.get("url") or "").strip()
        snippet = " ".join(str(hit.get("body") or "").split())
        if not url.startswith(("https://", "http://")):
            continue

        excerpt = ""
        try:
            page = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; ChemSphereAI/1.0)"},
                timeout=(4, 8)
            )
            if page.ok and "text/html" in page.headers.get("Content-Type", ""):
                passages = clean_page_text(page.text)
                if passages:
                    # Return extracted source wording, not an AI-generated rewrite.
                    excerpt = " ".join(passages[:3])[:1100]
        except requests.RequestException:
            pass

        results.append({
            "title": title[:180],
            "url": url,
            "snippet": (excerpt or snippet or "Open this source to read the full information.")[:1200]
        })

    return results


@app.route("/api/teach", methods=["POST"])
def teach():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please enter a message."}), 400

    simple = " ".join(question.lower().strip(" .!?").split())
    quick_replies = {
        "hi": "Hi! Welcome to ChemSphere AI. What would you like to explore today?",
        "hello": "Hello! How can I help you today?",
        "hey": "Hey! What are we discussing today?",
        "how are you": "I'm doing well and ready to help you. How are you?",
        "how are you doing": "I'm doing well and ready to help you. What would you like to talk about?",
        "hi how are you": "Hello! I'm doing well and ready to help. What would you like to explore today?",
        "hello how are you": "Hello! I'm doing well and ready to help. What would you like to explore today?",
        "good morning": "Good morning! What would you like to learn today?",
        "good afternoon": "Good afternoon! How can I help?",
        "good evening": "Good evening! What would you like to explore?",
        "thanks": "You're welcome! I'm happy to help.",
        "thank you": "You're welcome! Ask me anything."
    }
    if simple in quick_replies:
        return jsonify({"type": "chat", "answer": quick_replies[simple]})

    history = data.get("history", [])
    if not is_conversation_message(question):
        # Preserve enough context for short follow-ups such as "why?" or "explain that".
        search_query = question
        if len(question.split()) <= 5 and isinstance(history, list):
            previous = next(
                (str(item.get("content", "")) for item in reversed(history)
                 if isinstance(item, dict) and item.get("role") == "user"),
                ""
            )
            if previous:
                search_query = previous[:220] + " " + question

        sources = search_web(search_query)
        if not sources:
            return jsonify({
                "error": "Web search could not retrieve results right now. Check your internet connection and try again."
            }), 503
        return jsonify({
            "type": "search",
            "query": search_query,
            "sources": sources[:5],
            "answer": "I found these web sources. The excerpts below are taken from the listed pages; open a source to read its full context."
        })

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if isinstance(history, list):
        for item in history[-8:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in ("user", "assistant") and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content[:1400]})
    messages.append({"role": "user", "content": question})

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "stream": False,
                "keep_alive": "10m",
                "messages": messages,
                "think": False,
                "options": {"temperature": 0.35, "num_ctx": 1536, "num_predict": 180}
            },
            timeout=(5, 90)
        )
        response.raise_for_status()
        payload = response.json()
        answer = payload.get("message", {}).get("content", "").strip()
        if not answer:
            answer = payload.get("response", "").strip()
        if not answer:
            return jsonify({"error": "The local model returned an empty answer. Try again."}), 502
        return jsonify({"type": "chat", "answer": answer})

    except requests.exceptions.ConnectionError:
        return jsonify({"error": "Ollama is not reachable. Make sure Ollama is running and qwen3:1.7b is installed."}), 503
    except requests.exceptions.Timeout:
        return jsonify({"error": "The local chatbot is taking too long. Try a shorter message."}), 504
    except requests.exceptions.RequestException as exc:
        return jsonify({"error": f"Ollama request failed: {exc}"}), 502
    except Exception as exc:
        app.logger.exception("Unexpected error in /api/teach")
        return jsonify({"error": f"Unexpected server error: {exc}"}), 500

@app.route("/api/molecule")
def molecule():
    name = request.args.get("name", "").strip()
    if not name:
        return jsonify({"error": "Enter a molecule name."}), 400
    try:
        url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{requests.utils.quote(name)}/record/SDF"
        response = requests.get(url, params={"record_type": "3d"}, timeout=25)
        if response.status_code != 200:
            return jsonify({"error": "A 3D structure was not found for that name."}), 404
        return response.text, 200, {"Content-Type": "chemical/x-mdl-sdfile"}
    except requests.RequestException:
        return jsonify({"error": "Could not reach PubChem. Check your internet connection."}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False, threaded=True)
