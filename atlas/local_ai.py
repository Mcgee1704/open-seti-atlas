"""Structured chat over a local Ollama or OpenAI-compatible endpoint."""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class LocalOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("The local AI endpoint redirected the request.")


class LocalAI:
    def __init__(self, provider="ollama", origin=None, threads=2, device="cpu"):
        self.provider = provider
        fallback = "http://127.0.0.1:11434" if provider == "ollama" else "http://127.0.0.1:1234"
        parsed = urlsplit(origin or fallback)
        if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1", "localhost")
                or parsed.username or parsed.password or parsed.path not in ("", "/")
                or parsed.query or parsed.fragment or parsed.port is None):
            raise ValueError("Use a loopback HTTP origin with port, for example http://127.0.0.1:1234.")
        # Resolve the localhost spelling ourselves rather than consulting DNS.
        host = "[::1]" if parsed.hostname == "::1" else "127.0.0.1"
        self.origin = f"http://{host}:{parsed.port}"
        self.threads = threads
        self.device = device

    def request(self, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        request = Request(self.origin + path, data=data, headers={"Content-Type": "application/json"})
        try:
            with build_opener(ProxyHandler({}), LocalOnlyRedirect()).open(request, timeout=90) as response:
                return json.load(response)
        except HTTPError as error:
            raise RuntimeError(f"Local {self.provider} returned HTTP {error.code} for {path}.") from error
        except URLError as error:
            raise RuntimeError(f"Cannot reach the local {self.provider} server at {self.origin}.") from error

    def model_info(self, name):
        if self.provider == "ollama":
            for entry in self.request("/api/tags")["models"]:
                if name in (entry.get("name"), entry.get("model")):
                    if ("cloud" not in name.lower() and not entry.get("remote_host")
                            and entry.get("digest") and entry.get("size", 0) > 0):
                        return {"name": name, "digest": entry["digest"], "provider": self.provider,
                                "threads": self.threads, "device": self.device}
                    break
        elif any(entry.get("id") == name for entry in self.request("/v1/models")["data"]):
            # The compatibility protocol does not expose a weight digest or hardware settings.
            return {"name": name, "digest": None, "provider": self.provider}
        raise ValueError(f"Model {name!r} is not available on the selected local server.")

    def chat(self, name, messages, schema):
        if self.provider == "ollama":
            options = {"temperature": 0, "num_predict": 128, "num_thread": self.threads}
            if self.device == "cpu":
                options["num_gpu"] = 0
            return self.request("/api/chat", {
                "model": name, "messages": messages, "stream": False, "think": False,
                "keep_alive": "30s", "format": schema, "options": options,
            })["message"]["content"]
        payload = {
            "model": name, "messages": messages, "stream": False, "temperature": 0,
            "max_tokens": 256, "reasoning_effort": "none",
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "atlas_candidate_review", "strict": True, "schema": schema,
            }},
        }
        try:
            response = self.request("/v1/chat/completions", payload)
        except RuntimeError as error:
            cause = error.__cause__
            if not isinstance(cause, HTTPError) or cause.code not in (400, 422):
                raise
            del payload["reasoning_effort"]
            payload["max_tokens"] = 512
            response = self.request("/v1/chat/completions", payload)
        return response["choices"][0]["message"]["content"]
