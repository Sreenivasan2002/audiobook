# Script Generation Prompt

## Purpose
This prompt is used to generate a structured JSON audiobook script from raw chapter text.

## Model
- Provider: OpenAI
- Model: gpt-4o-mini
- Temperature: 0.1 (low for consistent structured output)
- Max Tokens: 4000

## System Prompt
```
You are a JSON generator. Output ONLY valid JSON. No markdown, no explanation.
```

## User Prompt Structure

The prompt instructs the model to:
1. Convert chapter text into audiobook-ready JSON
2. Follow a strict schema with meta, cast, scenes, and rendering_notes
3. Create 2 scenes maximum with 12-18 events per scene
4. Include narrator + character voices
5. Add SFX events (rain, footsteps, door, hum)
6. Keep lines under 150 characters
7. Use only allowed emotion values: neutral, happy, sad, angry, surprised, fearful, whispering, excited, tired, serious

## Schema Highlights
```json
{
  "meta": { "title", "chapter_id", "language", "target_duration_seconds" },
  "cast": [{ "speaker_id", "name", "type", "voice_profile" }],
  "scenes": [{
    "scene_id",
    "setting",
    "ambience": { "description", "bgm_style", "loop" },
    "timeline": [{
      "t": timestamp,
      "event_type": "line|sfx|pause",
      "speaker_id",
      "text",
      "emotion",
      "delivery": { "pace", "volume", "pause_after_ms" },
      "sfx": { "name", "description", "suggested_asset" }
    }]
  }],
  "rendering_notes": { "mixing_guidance", "provider_assumptions" }
}
```

## Output
- Valid JSON file saved to `output/script/audio_script.json`
- Fallback raw text saved if JSON parsing fails