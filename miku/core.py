"""Настройки, каталог провайдеров и сетевые вызовы (только стандартная библиотека)."""
import json, os, sys, urllib.request, urllib.error, threading

APP = "MikuDesktop"


def data_dir() -> str:
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    d = os.path.join(base, APP)
    os.makedirs(d, exist_ok=True)
    return d


def asset(*p) -> str:
    root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(root, "assets", *p)


DEFAULT_PERSONALITY = "Ты — дружелюбная, живая и остроумная пиксельная Хацунэ Мику, помощник на компьютере."

# kind: openai | gemini | anthropic
_OA = "/chat/completions"
PROVIDERS = [
    dict(id="gemini", title="Google Gemini", kind="gemini", url="https://generativelanguage.googleapis.com/v1beta/models", model="gemini-2.5-flash"),
    dict(id="openai", title="OpenAI", kind="openai", url="https://api.openai.com/v1" + _OA, model="gpt-4o-mini"),
    dict(id="anthropic", title="Anthropic (Claude)", kind="anthropic", url="https://api.anthropic.com/v1/messages", model="claude-sonnet-4-5"),
    dict(id="openrouter", title="OpenRouter", kind="openai", url="https://openrouter.ai/api/v1" + _OA, model="openrouter/free"),
    dict(id="groq", title="Groq", kind="openai", url="https://api.groq.com/openai/v1" + _OA, model="meta-llama/llama-4-scout-17b-16e-instruct"),
    dict(id="deepseek", title="DeepSeek (без зрения)", kind="openai", url="https://api.deepseek.com" + _OA, model="deepseek-chat"),
    dict(id="xai", title="xAI Grok", kind="openai", url="https://api.x.ai/v1" + _OA, model="grok-4"),
    dict(id="mistral", title="Mistral", kind="openai", url="https://api.mistral.ai/v1" + _OA, model="mistral-small-latest"),
    dict(id="together", title="Together AI", kind="openai", url="https://api.together.xyz/v1" + _OA, model="meta-llama/Llama-4-Scout-17B-16E-Instruct"),
    dict(id="fireworks", title="Fireworks", kind="openai", url="https://api.fireworks.ai/inference/v1" + _OA, model=""),
    dict(id="cerebras", title="Cerebras", kind="openai", url="https://api.cerebras.ai/v1" + _OA, model="llama-3.3-70b"),
    dict(id="sambanova", title="SambaNova", kind="openai", url="https://api.sambanova.ai/v1" + _OA, model="Meta-Llama-3.3-70B-Instruct"),
    dict(id="perplexity", title="Perplexity", kind="openai", url="https://api.perplexity.ai/chat/completions", model="sonar"),
    dict(id="nvidia", title="NVIDIA NIM", kind="openai", url="https://integrate.api.nvidia.com/v1" + _OA, model="meta/llama-3.1-70b-instruct"),
    dict(id="huggingface", title="Hugging Face Router", kind="openai", url="https://router.huggingface.co/v1" + _OA, model="Qwen/Qwen2.5-VL-7B-Instruct"),
    dict(id="github", title="GitHub Models", kind="openai", url="https://models.github.ai/inference" + _OA, model="openai/gpt-4o-mini"),
    dict(id="cohere", title="Cohere", kind="openai", url="https://api.cohere.ai/compatibility/v1" + _OA, model="command-a-03-2025"),
    dict(id="moonshot", title="Moonshot (Kimi)", kind="openai", url="https://api.moonshot.ai/v1" + _OA, model="kimi-k2-0905-preview"),
    dict(id="zhipu", title="Zhipu (GLM)", kind="openai", url="https://open.bigmodel.cn/api/paas/v4" + _OA, model="glm-4.5-flash"),
    dict(id="qwen", title="Alibaba Qwen", kind="openai", url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1" + _OA, model="qwen-vl-max"),
    dict(id="siliconflow", title="SiliconFlow", kind="openai", url="https://api.siliconflow.cn/v1" + _OA, model="Qwen/Qwen2.5-VL-72B-Instruct"),
    dict(id="ollama", title="Ollama (локально)", kind="openai", url="http://localhost:11434/v1" + _OA, model="llava", nokey=True),
    dict(id="lmstudio", title="LM Studio (локально)", kind="openai", url="http://localhost:1234/v1" + _OA, model="local-model", nokey=True),
    dict(id="custom", title="Свой провайдер (любой)", kind="openai", url="", model="", nokey=True),
]


def provider(pid: str) -> dict:
    return next((p for p in PROVIDERS if p["id"] == pid), PROVIDERS[0])


class Config:
    DEFAULTS = dict(provider="gemini", keys={}, urls={}, models={}, custom_kind="openai", personality=DEFAULT_PERSONALITY,
                    safe_mode=True, ask_first=False, max_steps=15, context_turns=30, chatter=1, type_ms=26,
                    walk=True, always_on_top=True, profiles=[], radial=True, hotkey=("<ctrl>+<cmd>+m" if sys.platform == "darwin" else "<ctrl>+<alt>+m"), history=[], notes="", pos=None)

    def __init__(self):
        self.path = os.path.join(data_dir(), "config.json")
        self.d = json.loads(json.dumps(self.DEFAULTS))
        try:
            with open(self.path, encoding="utf-8") as f:
                self.d.update(json.load(f))
        except Exception:
            pass

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def __getitem__(self, k): return self.d[k]
    def __setitem__(self, k, v): self.d[k] = v

    # значения текущего провайдера
    @property
    def pid(self): return self.d["provider"]
    @property
    def key(self): return self.d["keys"].get(self.pid, "")
    @property
    def url(self): return self.d["urls"].get(self.pid) or provider(self.pid)["url"]
    @property
    def model(self): return self.d["models"].get(self.pid) or provider(self.pid)["model"]
    @property
    def kind(self): return self.d["custom_kind"] if self.pid == "custom" else provider(self.pid)["kind"]

    def remember(self, role, text):
        h = self.d["history"]; h.append([role, text]); self.d["history"] = h[-120:]

    def add_fact(self, fact):
        fact = fact.strip()[:160]
        if fact and fact not in self.d["notes"]:
            self.d["notes"] = (self.d["notes"] + "\n• " + fact).strip()[-2000:]


class Cancelled(Exception):
    pass


_active = {"req": None}
_cancel = threading.Event()


def cancel_request():
    _cancel.set()


def reset_cancel():
    _cancel.clear()


def _http(url, body=None, headers=None, timeout=60):
    if _cancel.is_set():
        raise Cancelled()
    data = json.dumps(body).encode("utf-8") if body is not None else None
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:160]}")
    except urllib.error.URLError as e:
        raise ConnectionError(str(e.reason))
    if _cancel.is_set():
        raise Cancelled()
    return json.loads(txt)


def call_model(cfg: Config, prompt: str, image_b64=None, expect_json=False) -> str:
    kind, url, key, model = cfg.kind, cfg.url, cfg.key.strip(), cfg.model
    if not url:
        raise RuntimeError("Не указан URL провайдера")
    if kind == "gemini":
        parts = [{"text": prompt}]
        if image_b64:
            parts.append({"inlineData": {"mimeType": "image/jpeg", "data": image_b64}})
        body = {"contents": [{"parts": parts}]}
        if expect_json:
            body["generationConfig"] = {"responseMimeType": "application/json"}
        r = _http(f"{url.rstrip('/')}/{model}:generateContent?key={key}", body)
        return "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
    if kind == "anthropic":
        content = []
        if image_b64:
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64}})
        content.append({"type": "text", "text": prompt})
        r = _http(url, {"model": model, "max_tokens": 2048, "messages": [{"role": "user", "content": content}]},
                  {"x-api-key": key, "anthropic-version": "2023-06-01"})
        return "".join(b.get("text", "") for b in r.get("content", []))
    hdr = {"Authorization": "Bearer " + key} if key else {}
    def _send_oai(with_img):
        content = [{"type": "text", "text": prompt},
                   {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64}}] if (with_img and image_b64) else prompt
        r = _http(url, {"model": model, "messages": [{"role": "user", "content": content}]}, hdr)
        c = r["choices"][0]["message"].get("content") or ""
        return c if isinstance(c, str) else "".join(x.get("text", "") for x in c)
    try:
        return _send_oai(bool(image_b64))
    except RuntimeError as e:
        if image_b64 and ("HTTP 400" in str(e) or "HTTP 422" in str(e)):
            return _send_oai(False)
        raise


def fetch_models(cfg: Config):
    kind, url, key = cfg.kind, cfg.url, cfg.key.strip()
    if kind == "gemini":
        u = f"{url.rstrip('/').split('/models')[0]}/models?key={key}&pageSize=200"; hdr = {}
    elif kind == "anthropic":
        u = url.split("/v1/")[0] + "/v1/models?limit=200"; hdr = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    else:
        u = url.split("/chat/completions")[0].rstrip("/") + "/models"; hdr = {"Authorization": "Bearer " + key} if key else {}
    try:
        r = _http(u, None, hdr, 20)
    except RuntimeError as e:
        code = str(e)[:8]
        raise RuntimeError("Ключ не подошёл" if ("401" in code or "403" in code) else "У сервера нет списка моделей — впиши вручную" if "404" in code else str(e))
    arr = r.get("data") or r.get("models") or []
    out = []
    for o in arr:
        i = (o.get("id") or o.get("name") or "") if isinstance(o, dict) else str(o)
        i = i.replace("models/", "", 1)
        if i:
            out.append(i)
    return sorted(out)


def ping(cfg: Config):
    """None — всё работает, иначе текст ошибки."""
    try:
        reset_cancel()
        call_model(cfg, "Ответь одним словом: ок", None, False)
        return None
    except Exception as e:
        s = str(e)
        return "Ключ не подошёл (401/403)" if ("401" in s or "403" in s) else "Модель или URL не найдены (404)" if "404" in s else s[:160]
