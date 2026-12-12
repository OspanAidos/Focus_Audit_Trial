import getpass
import json
import os
import re
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ADDRESS = "127.0.0.1:48138"
ORIGIN = "http://" + ADDRESS
# Модель gpt-6.2-sol
MODEL = os.getenv("OPENAI_MODEL", "gpt-6.2-sol")

PAGE = """<!doctype html><html lang="ru">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Пробная попытка</title>
<style>body{max-width:740px;margin:3rem auto;padding:0 20px;color:#163c33;font:18px/1.6 system-ui}
article{border:1px solid #bad5ce;border-radius:12px;padding:20px}#question{white-space:pre-wrap}</style></head>
<body><h1>Пробная попытка</h1><p>Нажмите значок Focus Audit GPT и выделите вопрос мышью.</p>
<article><h2>Учебный вопрос</h2><p id="question" contenteditable="true">Какая команда SQL сохраняет изменения транзакции?</p></article>
<p>Вопрос можно отредактировать прямо в блоке выше.</p>
</body></html>"""

def request_answer(text, key):
    body = json.dumps({
        "model": MODEL, 
        "input": text, 
        "store": False,
        "instructions": "Дай краткий ответ на учебный вопрос на языке вопроса."
    }).encode()
    
    req = Request("https://api.openai.com/v1/responses", data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    })
    with urlopen(req, timeout=60) as response:
        data = json.load(response)
        
    result = " ".join(c["text"] for item in data.get("output", [])
                      for c in item.get("content", []) if c.get("type") == "output_text").strip()
    if not result:
        raise ValueError("Empty response")
    return result

class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, text, *, trial=False):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if trial:
            self.send_header("X-Focus-Audit", "trial")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def reply(self, status, data):
        self.send_body(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False))

    def do_GET(self):
        if self.headers.get("Host") != ADDRESS or self.path != "/":
            return self.send_error(404)
        self.send_body(200, "text/html; charset=utf-8", PAGE, trial=True)

    do_HEAD = do_GET

    def do_POST(self):
        origin = self.headers.get("Origin", "")
        allowed_origin = (
            not origin
            or re.fullmatch(r"chrome-extension://[a-p]{32}", origin)
        )
        if (self.path != "/answer" or self.headers.get("Host") != ADDRESS
                or self.headers.get("X-Focus-Trial") != "1"
                or not allowed_origin):
            return self.reply(403, {"error": "Недопустимый источник запроса."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 50000:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
            text = body["text"].strip()
            if not 0 < len(text) <= 4000:
                raise ValueError()
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply(400, {"error": "Выделите от 1 до 4000 символов."})
        try:
            result = request_answer(text, self.server.api_key)
        except HTTPError as exc:
            return self.reply(502, {"error": f"OpenAI API вернул HTTP {exc.code}."})
        except (OSError, ValueError, KeyError):
            return self.reply(502, {"error": "Ответ OpenAI не получен. Проверьте сеть."})
        self.reply(200, {"answer": result})

if __name__ == "__main__":
    key = os.getenv("OPENAI_API_KEY") or getpass.getpass("Ключ OpenAI API (ввод скрыт): ").strip()
    if not key:
        raise SystemExit("Ключ не введён.")
    with ThreadingHTTPServer(("127.0.0.1", 48138), Handler) as server:
        server.api_key = key
        print(f"Откройте {ORIGIN}. Для остановки нажмите Ctrl+C.", flush=True)
        webbrowser.open(ORIGIN)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass