import json
import re
import requests
from urllib.parse import quote_plus
from flask import Flask, request, render_template_string
from spellchecker import SpellChecker

app = Flask(__name__)

# Local Ollama configuration
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"  # or "mistral", "phi"

# Allowed domains for direct links (though we'll mostly build our own)
ALLOWED_DOMAINS = {
    "amazon.com", "amazon.co.uk", "amazon.ca", "amazon.de", "amazon.fr",
    "barnesandnoble.com", "books.google.com", "play.google.com",
    "kobo.com", "bookshop.org", "gutenberg.org", "archive.org"
}

# Initialize spell checker
spell = SpellChecker()

def correct_spelling(text):
    """
    Automatically correct spelling of words in a string.
    Preserves punctuation and original casing patterns.
    """
    if not text:
        return text

    # Split into tokens (words and non-words)
    tokens = re.findall(r'(\w+|\W+)', text)
    corrected_tokens = []

    for token in tokens:
        # If token contains only word characters (letters, digits, underscore)
        if re.fullmatch(r'\w+', token):
            # Detect original casing pattern
            original = token
            lower_token = token.lower()

            # Skip very short words or known correct words (optional speedup)
            if lower_token in spell:
                corrected_tokens.append(token)
                continue

            # Get correction (returns None if no suggestion)
            corrected = spell.correction(lower_token)
            if corrected is None:
                corrected_tokens.append(token)
                continue

            # Apply casing according to original
            if original.isupper():
                corrected = corrected.upper()
            elif original.istitle():
                corrected = corrected.capitalize()
            elif original[0].isupper():
                corrected = corrected.capitalize()
            else:
                corrected = corrected.lower()

            corrected_tokens.append(corrected)
        else:
            # Non-word token (punctuation, spaces, etc.) – keep as is
            corrected_tokens.append(token)

    return ''.join(corrected_tokens)

def build_book_url(title, author, site):
    """Build a correct, working URL for a given site using title and author."""
    # Correct spelling once
    title_corrected = correct_spelling(title)
    author_corrected = correct_spelling(author)

    # Create search query
    query = f"{title_corrected} {author_corrected}".strip()
    encoded_query = quote_plus(query)

    site = site.lower().replace(" ", "")

    if site in ["amazon", "amazon.com"]:
        return f"https://www.amazon.com/s?k={encoded_query}&i=stripbooks"
    elif site == "amazon.co.uk":
        return f"https://www.amazon.co.uk/s?k={encoded_query}&i=stripbooks"
    elif site in ["barnesandnoble", "barnesandnoble.com"]:
        return f"https://www.barnesandnoble.com/s/{encoded_query}"
    elif site in ["googlebooks", "google.books", "books.google.com"]:
        return f"https://books.google.com/books?q={encoded_query}"
    elif site in ["kobo", "kobo.com"]:
        return f"https://www.kobo.com/search?query={encoded_query}"
    elif site in ["bookshop", "bookshop.org"]:
        return f"https://bookshop.org/search?keywords={encoded_query}"
    elif site in ["gutenberg", "gutenberg.org"]:
        return f"https://www.gutenberg.org/ebooks/search/?query={encoded_query}"
    elif site in ["archive", "archive.org"]:
        return f"https://archive.org/search.php?query={encoded_query}"
    else:
        # Default to Amazon
        return f"https://www.amazon.com/s?k={encoded_query}&i=stripbooks"

def validate_url(url):
    """Check if URL's domain is allowed."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        allowed = any(domain == d or domain.endswith("." + d) for d in ALLOWED_DOMAINS)
        return allowed
    except:
        return False

def query_local_llm(prompt):
    """Send prompt to Ollama and return generated text."""
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.3,
                "max_tokens": 200
            },
            timeout=30
        )
        if response.status_code == 200:
            return response.json().get("response", "").strip()
        return None
    except Exception as e:
        print(f"LLM error: {e}")
        return None

def get_book_info(user_query):
    """Use local LLM to extract book title, author, and preferred site."""
    system_prompt = """You are a book search assistant. Extract the book title, author, and a preferred store/site from the user's query.
Respond with ONLY valid JSON in this format:
{
    "title": "Exact book title",
    "author": "Author name (or 'Unknown')",
    "site": "One of: amazon, googlebooks, barnesandnoble, kobo, bookshop, gutenberg, archive"
}

If the user doesn't specify a site, default to "amazon".
DO NOT include any other text. Only valid JSON."""

    full_prompt = f"{system_prompt}\n\nUser query: {user_query}"
    response_text = query_local_llm(full_prompt)
    if not response_text:
        return None

    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        response_text = json_match.group(0)

    try:
        data = json.loads(response_text)
        title = data.get("title", "").strip()
        author = data.get("author", "Unknown").strip()
        site = data.get("site", "amazon").strip()
        if not title:
            return None
        return {"title": title, "author": author, "site": site}
    except:
        return None

# HTML template (unchanged from original – uses corrected book_info)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>📚 AI Book Finder (Fixed URLs)</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #e9edf2 100%);
            margin: 0;
            padding: 20px;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        .container {
            max-width: 800px;
            width: 100%;
            background: white;
            border-radius: 24px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: #2c3e50;
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 { margin: 0; font-size: 2rem; }
        .header p { margin: 10px 0 0; opacity: 0.9; }
        .content { padding: 30px; }
        .search-form {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        textarea {
            width: 100%;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 12px;
            font-size: 1rem;
            font-family: inherit;
            resize: vertical;
        }
        button {
            background: #3498db;
            color: white;
            border: none;
            padding: 14px 28px;
            font-size: 1rem;
            border-radius: 40px;
            cursor: pointer;
            font-weight: bold;
        }
        button:hover { background: #2980b9; }
        .examples {
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 12px;
            font-size: 0.9rem;
        }
        .examples span {
            display: inline-block;
            background: #e9ecef;
            padding: 5px 12px;
            border-radius: 20px;
            margin: 5px;
            cursor: pointer;
        }
        .footer {
            text-align: center;
            padding: 20px;
            font-size: 0.8rem;
            color: #7f8c8d;
            border-top: 1px solid #eee;
        }
        .book-card {
            background: #fff;
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            border-left: 5px solid #3498db;
        }
        .book-title { font-size: 1.5rem; font-weight: bold; margin-bottom: 5px; color: #2c3e50; }
        .book-author { color: #7f8c8d; margin-bottom: 15px; }
        .redirect-info { margin: 20px 0; padding: 15px; background: #e8f4fd; border-radius: 12px; }
        .btn-link {
            display: inline-block;
            background: #27ae60;
            color: white;
            padding: 12px 24px;
            text-decoration: none;
            border-radius: 40px;
            margin-top: 10px;
        }
        .countdown { font-family: monospace; font-size: 1.2rem; font-weight: bold; color: #e67e22; }
        .error { background: #f8d7da; color: #721c24; padding: 15px; border-radius: 12px; margin-bottom: 20px; }
        .loading { text-align: center; padding: 40px; }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📖 AI Book Finder</h1>
            <p>Auto‑corrected spelling • Valid working links</p>
        </div>
        <div class="content">
            {% if error %}
            <div class="error">{{ error }}</div>
            {% endif %}
            {% if not book_info %}
            <form method="POST" class="search-form" id="searchForm">
                <textarea name="query" rows="3" placeholder="Describe the book you're looking for...&#10;Example: 'Dune by Frank Herbert' or 'Project Hail Mary'" required></textarea>
                <button type="submit" id="submitBtn">🔍 Find Book</button>
            </form>
            <div class="examples">
                <strong>✨ Try these (misspelled works too):</strong>
                <span onclick="document.querySelector('textarea').value='Pride and Prejudise by Jane Austin'">Pride and Prejudise (misspelled)</span>
                <span onclick="document.querySelector('textarea').value='The Hobbitt by J.R.R. Tolkien'">The Hobbitt</span>
                <span onclick="document.querySelector('textarea').value='Dun by Frank Herbert'">Dun</span>
            </div>
            {% else %}
            <div class="book-card">
                <div class="book-title">{{ book_info.title }} ✨ (spelling corrected)</div>
                <div class="book-author">by {{ book_info.author }}</div>
                <div class="redirect-info">
                    <p>✅ <strong>Working link created for {{ book_info.site }}:</strong></p>
                    <p><code>{{ book_info.url }}</code></p>
                    <p class="countdown">Redirecting in <span id="countdown">5</span> seconds...</p>
                    <a href="{{ book_info.url }}" class="btn-link" target="_blank">📖 Go Now</a>
                </div>
                <a href="/" style="color: #3498db;">← Search for another book</a>
            </div>
            <script>
                let timeLeft = 5;
                const timer = setInterval(() => {
                    timeLeft--;
                    document.getElementById('countdown').innerText = timeLeft;
                    if (timeLeft <= 0) {
                        clearInterval(timer);
                        window.location.href = "{{ book_info.url }}";
                    }
                }, 1000);
            </script>
            {% endif %}
        </div>
        <div class="footer">
            🤖 Local LLM (Ollama) + Auto spell correction • Amazon, Google Books, and more
        </div>
    </div>
    <script>
        const examples = document.querySelectorAll('.examples span');
        if(examples) examples.forEach(el => {
            el.onclick = () => {
                const textarea = document.querySelector('textarea');
                if(textarea) textarea.value = el.innerText;
            };
        });
        // Show loading on submit
        const form = document.getElementById('searchForm');
        if(form) {
            form.addEventListener('submit', function() {
                const btn = document.getElementById('submitBtn');
                btn.innerHTML = '⏳ Searching...';
                btn.disabled = true;
            });
        }
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        if not query:
            return render_template_string(HTML_TEMPLATE, book_info=None, error="Please enter a book query.")

        # Step 1: Get title, author, site from LLM
        book_data = get_book_info(query)
        if not book_data:
            return render_template_string(HTML_TEMPLATE, book_info=None,
                error="Could not understand the query. Please try again with a book title or author.")

        # Step 2: Build URL using corrected spelling (one single correction)
        url = build_book_url(book_data['title'], book_data['author'], book_data['site'])

        # Step 3: Validate URL domain
        if not validate_url(url):
            # Fallback: generic Amazon search with corrected title
            corrected_title = correct_spelling(book_data['title'])
            url = f"https://www.amazon.com/s?k={quote_plus(corrected_title)}&i=stripbooks"
            book_data['site'] = "Amazon (fallback)"

        # Use the same corrected values for display (no double correction)
        final_title = correct_spelling(book_data['title'])
        final_author = correct_spelling(book_data['author'])

        book_info = {
            'title': final_title,
            'author': final_author,
            'site': book_data['site'].capitalize(),
            'url': url
        }

        return render_template_string(HTML_TEMPLATE, book_info=book_info)

    return render_template_string(HTML_TEMPLATE, book_info=None, error=None)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)