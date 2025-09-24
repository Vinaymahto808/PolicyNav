import requests
import json
import time
from collections import deque
from typing import List, Generator
import streamlit as st

RATE_LIMIT_REQUESTS = 15
RATE_LIMIT_WINDOW = 60  # seconds

class RateLimiter:
    def __init__(self, max_requests: int = RATE_LIMIT_REQUESTS, window: int = RATE_LIMIT_WINDOW):
        self.requests = deque()
        self.max_requests = max_requests
        self.window = window
    
    def allow_request(self) -> bool:
        now = time.time()
        while self.requests and self.requests[0] < now - self.window:
            self.requests.popleft()
        if len(self.requests) < self.max_requests:
            self.requests.append(now)
            return True
        return False
    
    def get_wait_time(self) -> float:
        if not self.requests or len(self.requests) < self.max_requests:
            return 0.0
        return max(0.0, self.requests[0] + self.window - time.time())

class OllamaPDFChatbot:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.timeout = (10, 180)

    def check_connection(self) -> bool:
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False

    def get_available_models(self) -> List[str]:
        endpoints = ["/api/tags", "/api/models", "/api/list"]
        for ep in endpoints:
            try:
                response = self.session.get(f"{self.base_url}{ep}", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    return self._parse_models(data)
            except:
                continue
        return []

    def _parse_models(self, data) -> List[str]:
        if isinstance(data, list):
            return [str(m) for m in data if m]
        if isinstance(data, dict):
            if "models" in data:
                models = data["models"]
                model_names = [m.get("name") or m.get("model") if isinstance(m, dict) else str(m) for m in models]
                return model_names
            return list(data.keys())
        return []

    def stream_response(self, prompt: str, context: str = "", system_prompt: str = "") -> Generator[str, None, None]:
        if not prompt.strip():
            yield "❌ Please enter a valid question."
            return

        if len(prompt) > 5000:
            yield "❌ Question too long. Keep under 5000 chars."
            return

        if not st.session_state.rate_limiter.allow_request():
            wait_time = st.session_state.rate_limiter.get_wait_time()
            yield f"⏳ Rate limit exceeded. Wait {wait_time:.1f}s."
            return

        payload = {
            "model": st.session_state.selected_model,
            "prompt": self._build_prompt(prompt, context, system_prompt),
            "stream": True,
            "options": {
                "temperature": st.session_state.temperature,
                "top_p": st.session_state.top_p,
                "top_k": st.session_state.top_k,
                "num_predict": st.session_state.max_tokens,
            }
        }
        if system_prompt:
            payload["system"] = system_prompt

        try:
            with self.session.post(f"{self.base_url}/api/generate", json=payload, stream=True, timeout=180) as response:
                if response.status_code != 200:
                    yield f"❌ Error {response.status_code}: {response.text[:500]}"
                    return

                full_response = ""
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    try:
                        json_line = json.loads(raw_line.strip())
                        if "response" in json_line:
                            token = json_line["response"]
                            full_response += token
                            yield token
                        if "error" in json_line:
                            yield f"\n❌ Error: {json_line['error']}"
                            break
                    except:
                        continue
        except requests.exceptions.ConnectionError:
            yield "❌ Could not connect to Ollama."
        except requests.exceptions.Timeout:
            yield "⏳ Request timeout. Try a smaller model."
        except Exception as e:
            yield f"❌ Unexpected error: {str(e)}"

    def _build_prompt(self, prompt: str, context: str, system_prompt: str) -> str:
        if not context:
            return prompt
        base_system = """You are a helpful AI assistant that answers based on document content. Be precise, factual, and cite pages."""
        return f"DOCUMENT CONTEXT:\n{context[:10000]}\n\nQUESTION: {prompt}\nINSTRUCTIONS: {base_system}"
