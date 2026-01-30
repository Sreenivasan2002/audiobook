import os
import json
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)


class BaseAgent:
    """Base class for all agents in the audiobook pipeline."""

    def __init__(self, name: str):
        self.name = name
        self.log_entries = []
        self.output = None

    def log(self, message: str):
        entry = f"[{self.name}] {message}"
        self.log_entries.append(entry)
        print(entry)

    def run(self, input_data: dict) -> dict:
        raise NotImplementedError

    def get_output(self) -> dict:
        return self.output


class LLMAgent(BaseAgent):
    """Agent that uses OpenAI LLM for its work."""

    def __init__(self, name: str, model: str = "gpt-4o-mini"):
        super().__init__(name)
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in .env")
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def call_llm(self, system_prompt: str, user_prompt: str, temperature: float = 0.3, max_tokens: int = 4096) -> str:
        self.log(f"Calling LLM ({self.model})...")
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content.strip()

    def call_llm_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 4096) -> dict:
        raw = self.call_llm(system_prompt, user_prompt, temperature, max_tokens)
        # Strip markdown fences if present
        if raw.startswith("```json"):
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif raw.startswith("```"):
            raw = raw.split("```")[1].split("```")[0].strip()
        return json.loads(raw)


class ToolAgent(BaseAgent):
    """Agent that uses external tools (TTS APIs, audio processing) rather than LLM."""

    def __init__(self, name: str):
        super().__init__(name)
