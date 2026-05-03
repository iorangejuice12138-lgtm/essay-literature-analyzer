import base64
from pathlib import Path
from typing import Generator, Optional

from prompt import SYSTEM_PROMPT, build_user_message


def _read_pdf_base64(file_path: str) -> str:
    with open(file_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def _extract_text(file_path: str) -> str:
    suffix = Path(file_path).suffix.lower()
    if suffix == ".pdf":
        try:
            import fitz
            doc = fitz.open(file_path)
            return "\n\n".join(page.get_text() for page in doc)
        except ImportError:
            return ""
    else:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def _get_content(file_path: Optional[str], text_input: Optional[str]):
    """Build user content from file and/or text input."""
    if file_path and Path(file_path).suffix.lower() == ".pdf":
        pdf_b64 = _read_pdf_base64(file_path)
        return [
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": pdf_b64,
                },
            },
            {
                "type": "text",
                "text": "Please analyze this literature according to the 9-dimension framework.",
            },
        ], None

    content = ""
    if file_path:
        content = _extract_text(file_path)
    if text_input and text_input.strip():
        content = text_input.strip()
    if not content:
        return None, "Error: No input provided. Please upload a file or paste text."

    return [{"type": "text", "text": build_user_message(content)}], None


def _analyze_anthropic(api_key, content, model):
    """Stream via Anthropic Claude API."""
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    with client.messages.stream(
        model=model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    ) as stream:
        for text in stream.text_stream:
            yield text


def _analyze_openai_compatible(api_key, content, model, base_url):
    """Stream via OpenAI-compatible API (DeepSeek, etc.)."""
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)

    # Flatten content blocks to plain text for OpenAI-compatible APIs
    if isinstance(content, list):
        parts = []
        for block in content:
            if block.get("type") == "text":
                parts.append(block["text"])
            elif block.get("type") == "document":
                parts.append("[PDF document provided — text extraction may be needed]")
        user_text = "\n".join(parts)
    else:
        user_text = str(content)

    response = client.chat.completions.create(
        model=model,
        max_tokens=8192,
        stream=True,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_text},
        ],
    )
    for chunk in response:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


PROVIDERS = {
    "anthropic": {
        "name": "Anthropic (Claude)",
        "models": {
            "claude-sonnet-4-6": "Claude Sonnet (Recommended)",
            "claude-opus-4-7": "Claude Opus",
            "claude-haiku-4-5-20251001": "Claude Haiku (Fast)",
        },
        "base_url": None,
        "supports_pdf": True,
    },
    "deepseek": {
        "name": "DeepSeek",
        "models": {
            "deepseek-chat": "DeepSeek V3",
            "deepseek-reasoner": "DeepSeek R1",
        },
        "base_url": "https://api.deepseek.com",
        "supports_pdf": False,
    },
}


def analyze(
    api_key: str,
    file_path: Optional[str] = None,
    text_input: Optional[str] = None,
    model: str = "claude-sonnet-4-6",
    provider: str = "anthropic",
) -> Generator[str, None, None]:
    """Stream analysis results. Yields text chunks."""
    content, err = _get_content(file_path, text_input)
    if err:
        yield err
        return

    if provider == "anthropic":
        yield from _analyze_anthropic(api_key, content, model)
    else:
        info = PROVIDERS.get(provider)
        if not info:
            yield f"Error: Unknown provider '{provider}'"
            return
        yield from _analyze_openai_compatible(api_key, content, model, info["base_url"])
