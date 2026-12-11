"""Run the CodeAlpha translator with python app.py."""
import argparse
import json
import re
from html import unescape
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
LANGUAGES = json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))
LIMIT = 1000
MYMEMORY_LIMIT = 500
MYMEMORY_CODES = {
    "eng": "en", "spa": "es", "fra": "fr", "por": "pt", "cat": "ca",
    "ita": "it", "ron": "ro", "glg": "gl", "epo": "eo",
}
UPSTREAM_ERRORS = (OSError, HTTPException, ValueError, KeyError, TypeError)


def fetch_translation(url, params, timeout):
    with urlopen(url + "?" + urlencode(params), timeout=timeout) as response:
        result = json.load(response)
    if (not isinstance(result, dict) or str(result.get("responseStatus")) != "200"
            or result.get("quotaFinished")):
        raise ValueError("Translation service unavailable.")
    output = result["responseData"]["translatedText"]
    if not isinstance(output, str) or not output.strip():
        raise ValueError("Empty translation.")
    return output


def translate_with_mymemory(text, source, target):
    pair = f"{MYMEMORY_CODES[source]}|{MYMEMORY_CODES[target]}"
    translated = []
    for line in text.splitlines(keepends=True):
        remaining = line.rstrip()
        ending = line[len(remaining):]
        while remaining:
            encoded = remaining.encode("utf-8")
            chunk = encoded[:MYMEMORY_LIMIT].decode("utf-8", errors="ignore")
            separator = ""
            if len(encoded) > MYMEMORY_LIMIT:
                # Prefer a word boundary, preserving the original whitespace.
                spaces = list(re.finditer(r"\s+", chunk))
                if spaces and spaces[-1].start() > 0:
                    chunk = chunk[:spaces[-1].start()]
                    suffix = remaining[len(chunk):]
                    separator = suffix[:len(suffix) - len(suffix.lstrip())]
            output = fetch_translation(
                "https://api.mymemory.translated.net/get",
                {"q": chunk, "langpair": pair},
                timeout=10,
            )
            translated.extend((unescape(output), separator))
            remaining = remaining[len(chunk) + len(separator):]
        translated.append(ending)
    return "".join(translated)


def translate(text, source, target):
    try:
        return fetch_translation(
            "https://apertium.org/apy/translate",
            {"q": text, "langpair": f"{source}|{target}", "markUnknown": "no"},
            timeout=3,
        )
    except UPSTREAM_ERRORS:
        return translate_with_mymemory(text, source, target)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, value, mime="application/json; charset=utf-8"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/translate":
            self.send_response(308)
            self.send_header("Location", "/translate/")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif path in ("/", "/translate/"):
            self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif path in ("/languages", "/translate/languages"):
            self.reply(200, LANGUAGES)
        else:
            self.reply(404, {"error": "Page not found."})

    def do_POST(self):
        if self.path not in ("/api/translate", "/translate/api/translate"):
            return self.reply(404, {"error": "Page not found."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            source, target, text = data["source"], data["target"], data["text"]
            if not isinstance(text, str) or len(text) > LIMIT or not text.strip():
                raise ValueError
            text.encode("utf-8")
            if target not in LANGUAGES[source]["targets"]:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "Choose a supported language pair and enter up to 1,000 characters."})
        try:
            output = translate(text.strip(), source, target)
        except UPSTREAM_ERRORS:
            return self.reply(502, {"error": "The translation services are unavailable. Please try again later."})
        self.reply(200, {"translation": output})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3001)
    args = parser.parse_args()
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f"Translator ready at http://{args.host}:{server.server_port}", flush=True)
        server.serve_forever()
