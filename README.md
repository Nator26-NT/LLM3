# 📚 Local AI Library Assistant

A Flask web application that uses a **local LLM** (via Ollama) to help users find free legal books online. The AI interprets natural language queries, suggests a matching book, and redirects the user to a free copy from trusted sources like Project Gutenberg, Internet Archive, Standard Ebooks, etc.

## Features

- 🔍 **Natural language search** – describe what you want to read
- 🤖 **Local LLM** – no API keys, no internet required after setup
- 📖 **Free & legal books** – only public domain or openly licensed works
- 🔐 **Domain whitelist** – safe redirects only to trusted free book sites
- ⏱️ **Auto‑redirect** – takes you to the book after 5 seconds
- 📦 **Less than 5 files** – simple and lightweight

## Requirements

- Python 3.8+
- [Ollama](https://ollama.com) installed and running
- At least one Ollama model pulled (e.g., `llama3.2`, `mistral`, `phi`)

## Installation

1. **Clone or download** the project files: