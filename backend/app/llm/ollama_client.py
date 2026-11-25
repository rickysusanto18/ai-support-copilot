import json
import httpx

from collections.abc import Iterator
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.llm import LLMAnswer

class LLMServiceError(Exception):
    """Raised when the LLM service cannot produce a valid response"""

class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model

    def generate(self, prompt: str) -> LLMAnswer:
        # Call the Model
        try:
            response = httpx.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=120.0,
            )

            response.raise_for_status()

        except httpx.HTTPError as exc:
            raise LLMServiceError("Unavailable LLM Service") from exc

        try:
            data = response.json()
            raw_response = data["response"]
            parsed_response = json.loads(raw_response)

        except (ValueError, KeyError) as exc:
            raise LLMServiceError(
                f"The LLM returned invalid response 1: {exc}"
            ) from exc

        # Return the data and also try to validate it
        try:
            return LLMAnswer.model_validate(parsed_response)

        except ValidationError as exc:
            raise LLMServiceError(
                f"The LLM returned invalid response 2: {exc}"
            ) from exc

    def generate_stream(self, prompt: str) -> Iterator[str]:
        """Stream generated text fragments from Ollama"""

        try:
            with httpx.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": True,
                },
                timeout=120.0,
            ) as response:
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line:
                        continue

                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise LLMServiceError(
                            "Ollama returned invalid streaming JSON"
                        ) from exc

                    if data.get("error"):
                        raise LLMServiceError(
                            f"Ollama streaming error: {data['error']}"
                        )

                    fragment = data.get("response", "")

                    if fragment:
                        yield fragment

                    if data.get("done", False):
                        break

        except httpx.HTTPError as exc:
            raise LLMServiceError("Unavailable LLM Service during streaming.") from exc


ollama_client = OllamaClient()