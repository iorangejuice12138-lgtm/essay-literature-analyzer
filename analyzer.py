import base64
from pathlib import Path
from typing import Generator, Optional

import anthropic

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


def analyze(
    api_key: str,
    file_path: Optional[str] = None,
    text_input: Optional[str] = None,
    model: str = "claude-sonnet-4-6",
) -> Generator[str, None, None]:
    """Stream analysis results. Yields text chunks."""
    client = anthropic.Anthropic(api_key=api_key)

    if file_path and Path(file_path).suffix.lower() == ".pdf":
        pdf_b64 = _read_pdf_base64(file_path)
        user_content = [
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
        ]
    else:
        content = ""
        if file_path:
            content = _extract_text(file_path)
        if text_input and text_input.strip():
            content = text_input.strip()
        if not content:
            yield "Error: No input provided. Please upload a file or paste text."
            return
        user_content = [{"type": "text", "text": build_user_message(content)}]

    with client.messages.stream(
        model=model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    ) as stream:
        for text in stream.text_stream:
            yield text
