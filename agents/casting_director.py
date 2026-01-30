import json
import os
from agents.base_agent import LLMAgent


# Default voice mappings for OpenAI TTS
OPENAI_VOICES = {
    "nova": "Warm, professional female voice",
    "shimmer": "Soft, young female voice",
    "onyx": "Deep, authoritative male voice",
    "alloy": "Neutral, balanced voice",
    "echo": "Clear, mid-range male voice",
    "fable": "Expressive, British-accented voice",
}


class CastingDirectorAgent(LLMAgent):
    """
    Takes the cast from audio_script.json and assigns TTS voice IDs.
    Documents the rationale for each voice choice.
    Outputs a voice_map and casting_prompt.md.
    """

    def __init__(self, model: str = "gpt-4o-mini"):
        super().__init__("CastingDirector", model)

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            script: dict - full audio_script.json
            feedback: str | None - QA feedback for revision
        """
        script = input_data["script"]
        cast = script.get("cast", [])
        feedback = input_data.get("feedback")

        self.log(f"Casting {len(cast)} speakers...")

        # Use LLM to reason about casting, then map to available voices
        cast_json = json.dumps(cast, indent=2)
        available_voices = json.dumps(OPENAI_VOICES, indent=2)

        revision_note = ""
        if feedback:
            revision_note = f"\nPREVIOUS FEEDBACK TO ADDRESS:\n{feedback}\n"

        prompt = f"""You are a casting director for an audiobook.

Given the cast and available OpenAI TTS voices, assign the best voice for each speaker.
{revision_note}
CAST:
{cast_json}

AVAILABLE VOICES:
{available_voices}

Rules:
- Each speaker must get a UNIQUE voice (no duplicates)
- Match voice characteristics to character profile (age, gender, tone)
- Narrator should sound warm and professional
- Provide rationale for each choice

Return ONLY JSON:
{{
  "voice_map": {{
    "speaker_id": "voice_name"
  }},
  "rationale": [
    {{
      "speaker_id": "spk_xxx",
      "voice": "voice_name",
      "reason": "Why this voice fits"
    }}
  ]
}}
"""
        result = self.call_llm_json(
            "You are a JSON generator. Return ONLY valid JSON.",
            prompt,
        )

        voice_map = result.get("voice_map", {})
        rationale = result.get("rationale", [])

        # Write casting_prompt.md
        os.makedirs("output/prompts", exist_ok=True)
        with open("output/prompts/casting_prompt.md", "w", encoding="utf-8") as f:
            f.write("# Casting Decisions\n\n")
            f.write(f"**Cast size:** {len(cast)} speakers\n")
            f.write(f"**TTS Provider:** OpenAI\n\n")
            f.write("## Voice Assignments\n\n")
            for entry in rationale:
                f.write(f"### {entry['speaker_id']}\n")
                f.write(f"- **Voice:** {entry['voice']}\n")
                f.write(f"- **Reason:** {entry['reason']}\n\n")

        self.output = {
            "voice_map": voice_map,
            "rationale": rationale,
            "status": "success",
        }
        self.log(f"Assigned voices: {voice_map}")
        return self.output
