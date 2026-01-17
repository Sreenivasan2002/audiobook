import os
import json
from openai import OpenAI
from dotenv import load_dotenv

# Load API keys from .env file
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("ERROR: OPENAI_API_KEY not found in .env file")
    exit(1)

client = OpenAI(api_key=OPENAI_API_KEY)

# Read chapter text
with open("chapter.txt", "r", encoding="utf-8") as f:
    chapter_text = f.read().strip()

# Truncate chapter to avoid too long output
chapter_text = chapter_text[:3000]

print("Generating audio script from chapter...")

system_prompt = """You are a JSON generator. Output ONLY valid JSON. No markdown, no explanation."""

user_prompt = f"""
Convert this story chapter into an audiobook script JSON.

STRICT RULES:
- Output ONLY valid JSON, nothing else
- Start with {{ and end with }}
- Keep it SHORT: 2 scenes max, 12-18 events per scene

REQUIRED JSON STRUCTURE:
{{
  "meta": {{
    "title": "The Copper Key",
    "chapter_id": "chapter_03",
    "language": "en",
    "target_duration_seconds": 180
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

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ],
    temperature=0.1,
    max_tokens=4000
)

result = response.choices[0].message.content.strip()

# Clean markdown fences
if result.startswith("```json"):
    result = result.split("```json")[1].split("```")[0].strip()
elif result.startswith("```"):
    result = result.split("```")[1].split("```")[0].strip()

try:
    script_data = json.loads(result)
    
    os.makedirs("output/script", exist_ok=True)
    with open("output/script/audio_script.json", "w", encoding="utf-8") as f:
        json.dump(script_data, f, indent=2, ensure_ascii=False)
    
    print("SUCCESS! Saved to: output/script/audio_script.json")
    print(f"Scenes: {len(script_data['scenes'])}")
    print(f"Cast: {len(script_data['cast'])}")
    
    for scene in script_data['scenes']:
        print(f"  - {scene['scene_id']}: {len(scene['timeline'])} events")

except json.JSONDecodeError as e:
    print(f"JSON parsing failed: {e}")
    with open("output/script/raw_output.txt", "w", encoding="utf-8") as f:
        f.write(result)
    print("Raw output saved to: output/script/raw_output.txt")