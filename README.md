---
title: Universal Literature Analyzer
emoji: 📚
colorFrom: blue
colorTo: purple
sdk: docker
app_file: app.py
pinned: true
license: mit
---

# Universal Literature Analyzer

A cross-disciplinary academic paper analysis tool powered by Claude AI.

Upload any academic paper (PDF) or paste text, and get a structured 9-dimension analysis:

1. One-Sentence Summary
2. Core Findings & Key Points
3. The Pivot — Key Innovation
4. Article Framework
5. Knowledge Context
6. Key Terminology Explained
7. Practical Implementation Guide
8. Personal Insights
9. Follow-Up Questions

## Quick Start

### Local Run

```bash
pip install -r requirements.txt
python app.py
# Open http://localhost:7860
```

### Deploy to Hugging Face Spaces

1. Create a new Space at [huggingface.co/new-space](https://huggingface.co/new-space)
2. Select **Docker** as the SDK
3. Upload all files from this directory
4. The app will build and run automatically

## Usage

1. Enter your Anthropic API key (get one at [console.anthropic.com](https://console.anthropic.com))
2. Upload a PDF or paste text
3. Click "Analyze"

Your API key is never stored on the server.
