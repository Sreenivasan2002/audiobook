# Audiobook Generator - TTS with Multi-Speaker + Emotions + SFX/BGM

Generate an audiobook-ready audio file from a text chapter with multiple speakers, emotions, and sound effects.

## Features

- ✅ **Multi-speaker TTS** - Distinct voices for narrator and characters
- ✅ **Emotion control** - Happy, sad, angry, fearful, whispering, etc.
- ✅ **SFX integration** - Rain, footsteps, door, thunder, electrical hum
- ✅ **BGM support** - Ambient background music
- ✅ **Dual TTS providers** - OpenAI TTS and ElevenLabs
- ✅ **Structured script** - JSON + Markdown output

## Output Structure
```
output/
├── manifest.json
├── script/
│   ├── audio_script.json      # Structured audiobook script
│   └── audio_script.md        # Human-readable script
├── audio/
│   ├── scene_01.mp3           # Scene 1 (OpenAI)
│   ├── scene_02.mp3           # Scene 2 (OpenAI)
│   ├── audiobook_final.mp3    # Combined (no SFX)
│   ├── audiobook_openai_full_mix.mp3  # With SFX/BGM
│   └── elevenlabs/
│       ├── scene_01.mp3
│       ├── scene_02.mp3
│       ├── audiobook_elevenlabs.mp3
│       └── audiobook_elevenlabs_full_mix.mp3  # With SFX/BGM
└── prompts/
    ├── script_prompt.md
    └── casting_prompt.md
sfx/
├── rain.wav
├── footsteps.wav
├── door.wav
├── hum.wav
├── thunder.wav
└── bgm_suspense.wav
```

## Requirements

- Python 3.8+
- OpenAI API key
- ElevenLabs API key (optional, for better voice quality)
- FFmpeg (for audio processing)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/audiobook-tts.git
cd audiobook-tts
```

2. Create virtual environment:
```bash
python -m venv venv

# Windows
.\venv\Scripts\Activate

# Linux/Mac
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up API keys:
```bash
cp .env.example .env
# Edit .env and add your API keys
```

## Usage

### Step 1: Add your story
Edit `chapter.txt` with your story text (600-1200 words recommended).

### Step 2: Generate audio script
```bash
python generate_script.py
```

### Step 3: Generate TTS audio

**OpenAI TTS:**
```bash
python generate_audio.py
```

**ElevenLabs TTS (better quality):**
```bash
python generate_audio_elevenlabs.py
```

### Step 4: Mix with SFX/BGM
```bash
python mix_audio_final.py
```

## Voice Mapping

| Character | OpenAI Voice | ElevenLabs Voice | Description |
|-----------|--------------|------------------|-------------|
| Narrator | nova | Bella | Warm female storytelling |
| Mira | shimmer | Gigi | Young female protagonist |
| Jonah | onyx | Daniel | Mysterious male character |

## Emotion Support

| Emotion | OpenAI (via markup) | ElevenLabs (via settings) |
|---------|---------------------|---------------------------|
| neutral | Default | stability: 0.5, style: 0.0 |
| happy | - | stability: 0.4, style: 0.3 |
| sad | Leading ellipsis | stability: 0.7, style: 0.2 |
| angry | CAPS/emphasis | stability: 0.3, style: 0.5 |
| fearful | Leading ellipsis | stability: 0.6, style: 0.3 |
| whispering | Surrounding ellipsis | stability: 0.8, style: 0.1 |
| excited | CAPS/emphasis | stability: 0.3, style: 0.5 |
| surprised | Exclamation mark | stability: 0.3, style: 0.4 |

## Audio Versions Explained

| File | Description |
|------|-------------|
| `audiobook_final.mp3` | OpenAI TTS only, no SFX |
| `audiobook_final_mix.mp3` | OpenAI TTS + basic SFX |
| `audiobook_openai_full_mix.mp3` | OpenAI TTS + SFX + BGM |
| `audiobook_elevenlabs.mp3` | ElevenLabs TTS only |
| `audiobook_elevenlabs_full_mix.mp3` | ElevenLabs TTS + SFX + BGM |

## Known Limitations

1. OpenAI TTS has no direct emotion parameters - approximated via text markup
2. ElevenLabs emotions controlled via stability/style settings
3. SFX are programmatically generated placeholders (can be replaced with real assets)
4. Timestamps in script are approximate

## Tech Stack

- **Script Generation:** OpenAI GPT-4o-mini
- **TTS (Primary):** OpenAI tts-1
- **TTS (Enhanced):** ElevenLabs eleven_multilingual_v2
- **Audio Processing:** pydub
- **SFX Generation:** pydub generators

## License

For educational/assessment purposes.

## Author

Sreenivasan