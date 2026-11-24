"""
SAKJI AI - Ollama Service
Handles all communication with the local Ollama API.
"""
import json
import asyncio
import logging
from typing import AsyncIterator, List, Dict, Optional, Any
import httpx

from config.settings import settings

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    pass


class OllamaService:
    def __init__(self):
        self.base_url = settings.ollama_url
        self.model = settings.ollama_model
        self.timeout = settings.ollama_timeout

    async def health_check(self) -> Dict[str, Any]:
        """Check Ollama is running and model is available."""
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [m["name"] for m in data.get("models", [])]
                model_available = any(
                    self.model in m or m in self.model
                    for m in models
                )
                return {
                    "status": "ok",
                    "ollama_version": data.get("version", "unknown"),
                    "available_models": models,
                    "configured_model": self.model,
                    "model_available": model_available,
                }
            except Exception as e:
                raise OllamaError(f"Cannot connect to Ollama at {self.base_url}: {e}")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        Send a chat completion request to Ollama.
        Returns the full response (non-streaming).
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature or settings.ollama_temperature,
                "num_ctx": 8192,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                resp = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                resp.raise_for_status()
                return resp.json()
            except httpx.TimeoutException:
                raise OllamaError(f"Ollama request timed out after {self.timeout}s")
            except httpx.HTTPStatusError as e:
                raise OllamaError(f"Ollama HTTP error {e.response.status_code}: {e.response.text}")
            except Exception as e:
                raise OllamaError(f"Ollama request failed: {e}")

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion from Ollama.
        Yields text chunks as they arrive.
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature or settings.ollama_temperature,
                "num_ctx": 8192,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST", f"{self.base_url}/api/chat", json=payload
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                        if chunk.get("message", {}).get("content"):
                            yield chunk["message"]["content"]
                        if chunk.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue

    async def generate(self, prompt: str, temperature: Optional[float] = None) -> str:
        """Simple text generation (non-chat)."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature or settings.ollama_temperature},
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/api/generate", json=payload)
            resp.raise_for_status()
            return resp.json().get("response", "")


ollama_service = OllamaService()
