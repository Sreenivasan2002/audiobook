import json
from agents.base_agent import LLMAgent


class ScriptWriterAgent(LLMAgent):
    """
    Reads chapter text and generates a structured audiobook script (audio_script.json).
    Uses LLM to convert prose into scenes with speaker attribution, emotions, SFX cues.
    """

    def __init__(self, model: str = "gpt-4o-mini"):
        super().__init__("ScriptWriter", model)

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            chapter_text: str - raw chapter text
            title: str - book title
            chapter_id: str - chapter identifier
            target_duration: int - target duration in seconds
            feedback: str | None - feedback from QA agent for revision
        """
        chapter_text = input_data["chapter_text"][:3000]
        title = input_data.get("title", "Untitled")
        chapter_id = input_data.get("chapter_id", "chapter_01")
        target_duration = input_data.get("target_duration", 180)
        feedback = input_data.get("feedback")

        self.log(f"Generating script for '{title}' ({len(chapter_text)} chars)")

        system_prompt = "You are a JSON generator. Output ONLY valid JSON. No markdown, no explanation."

        revision_instruction = ""
        if feedback:
            revision_instruction = f"""

IMPORTANT: A QA reviewer found issues with your previous attempt. Fix these problems:
{feedback}

"""

        user_prompt = f"""
Convert this story chapter into an audiobook script JSON.
{revision_instruction}
STRICT RULES:
- Output ONLY valid JSON, nothing else
- Start with {{ and end with }}
- Keep it SHORT: 2 scenes max, 12-18 events per scene

REQUIRED JSON STRUCTURE:
{{
  "meta": {{
    "title": "{title}",
    "chapter_id": "{chapter_id}",
    "language": "en",
    "target_duration_seconds": {target_duration}
  }},
  "cast": [
    {{
      "speaker_id": "spk_narrator",
      "name": "Narrator",
      "type": "narrator",
      "voice_profile": {{
        "age": "adult",
        "gender_presentation": "female",
        "tone": "warm storytelling",
        "pace": "medium",
        "accent": "",
        "notes": "Main narrator"
      }}
    }},
    {{
      "speaker_id": "spk_mira",
      "name": "Mira",
      "type": "character",
      "voice_profile": {{
        "age": "teen",
        "gender_presentation": "female",
        "tone": "cautious",
        "pace": "medium",
        "accent": "",
        "notes": "Protagonist"
      }}
    }},
    {{
      "speaker_id": "spk_jonah",
      "name": "Jonah",
      "type": "character",
      "voice_profile": {{
        "age": "adult",
        "gender_presentation": "male",
        "tone": "mysterious",
        "pace": "medium",
        "accent": "",
        "notes": "Mysterious stranger"
      }}
    }}
  ],
  "scenes": [
    {{
      "scene_id": "scene_01",
      "setting": "Rainy train station at night",
      "ambience": {{
        "description": "Rain and distant thunder",
        "bgm_style": "suspenseful ambient",
        "loop": true
      }},
      "timeline": [
        {{
          "t": 0,
          "event_type": "sfx",
          "speaker_id": "",
          "text": "",
          "emotion": "",
          "delivery": {{"pace": "medium", "volume": "normal", "pause_after_ms": 0}},
          "sfx": {{"name": "rain", "description": "steady rain", "suggested_asset": "rain.wav"}}
        }},
        {{
          "t": 2,
          "event_type": "line",
          "speaker_id": "spk_narrator",
          "text": "The rain started as a polite tapping.",
          "emotion": "neutral",
          "delivery": {{"pace": "medium", "volume": "normal", "pause_after_ms": 300}},
          "sfx": {{"name": "", "description": "", "suggested_asset": ""}}
        }}
      ]
    }}
  ],
  "rendering_notes": {{
    "mixing_guidance": ["Duck BGM under dialogue", "Fade SFX naturally"],
    "provider_assumptions": ["Using OpenAI TTS", "Emotions via text markup"]
  }}
}}

EMOTIONS: neutral, happy, sad, angry, surprised, fearful, whispering, excited, tired, serious

Create 2 scenes:
- Scene 1: Mira arrives at station, walks to Platform Nine
- Scene 2: Meets Jonah, dialogue, then danger arrives

Keep lines under 150 chars. Include SFX: rain, footsteps, door, hum.

CHAPTER:
\"\"\"{chapter_text}\"\"\"

Return ONLY the JSON.
"""

        script_data = self.call_llm_json(system_prompt, user_prompt, temperature=0.1, max_tokens=4000)

        self.output = {
            "script": script_data,
            "status": "success",
        }
        self.log(f"Generated {len(script_data.get('scenes', []))} scenes, {len(script_data.get('cast', []))} cast members")
        return self.output
