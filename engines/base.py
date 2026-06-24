import json
from openai import OpenAI
from core.config import settings
from core.logger import logger

class OpenRouterClient:
    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.OPENROUTER_API_KEY,
        )
        self.model = "google/gemini-2.5-pro" # Default model for intelligence tasks

    def extract_json(self, prompt: str) -> dict:
        """Call OpenRouter and expect a JSON response."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a financial analyst engine. Output only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            logger.error("OpenRouter API call failed", error=str(e))
            return {}
