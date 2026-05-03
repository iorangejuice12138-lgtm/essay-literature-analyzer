import json
import os
import tempfile
from pathlib import Path

from flask import Flask, Response, request

from analyzer import analyze, PROVIDERS

app = Flask(__name__)

INDEX_HTML = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")


@app.route("/")
def index():
    return INDEX_HTML


@app.route("/analyze", methods=["POST"])
def analyze_route():
    api_key = request.form.get("api_key", "").strip()
    if not api_key:
        return Response("Error: API key required", status=400)

    provider = request.form.get("provider", "anthropic")
    model = request.form.get("model", "claude-sonnet-4-6")
    text_input = request.form.get("text_input", "").strip() or None

    file_path = None
    if "file" in request.files:
        f = request.files["file"]
        if f.filename:
            suffix = os.path.splitext(f.filename)[1]
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            f.save(tmp.name)
            file_path = tmp.name

    def generate():
        try:
            for chunk in analyze(
                api_key=api_key,
                file_path=file_path,
                text_input=text_input,
                model=model,
                provider=provider,
            ):
                yield f"data: {json.dumps({'text': chunk})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            if file_path and os.path.exists(file_path):
                os.unlink(file_path)
        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype="text/event-stream")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7860, debug=False)
