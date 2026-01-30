# Audiobook Generator — Multi-Agent AI Pipeline

> **Turn any text chapter into a fully produced audiobook** with distinct character voices, emotions, sound effects, and background music — all orchestrated by AI agents that build, evaluate, and self-correct.

---

## Architecture — Multi-Agent System

This project uses **6 specialized AI agents** working in a pipeline, where a **QA Evaluator agent reviews every stage** and triggers automatic retries with feedback if quality checks fail.

```
                    ┌─────────────────────────┐
                    │    ORCHESTRATOR AGENT    │
                    │  (manages full pipeline) │
                    └────┬───┬───┬───┬───┬────┘
                         │   │   │   │   │
          ┌──────────────┘   │   │   │   └──────────────┐
          ▼                  ▼   │   ▼                  ▼
  ┌───────────────┐  ┌──────────┐│┌──────────┐  ┌──────────────┐
  │ SCRIPT WRITER │  │ CASTING  │││   TTS    │  │  SFX / MIX   │
  │    AGENT      │  │ DIRECTOR │││ PRODUCER │  │   ENGINEER   │
  │               │  │  AGENT   │││  AGENT   │  │    AGENT     │
  │ Converts text │  │ Assigns  │││ Generates│  │ Generates &  │
  │ to structured │  │ unique   │││ speech   │  │ mixes sound  │
  │ JSON script   │  │ voices   │││ audio    │  │ effects/BGM  │
  └───────┬───────┘  └────┬─────┘│└────┬─────┘  └──────┬───────┘
          │               │      │     │               │
          ▼               ▼      ▼     ▼               ▼
        ┌─────────────────────────────────────────────────┐
        │              QA EVALUATOR AGENT                  │
        │                                                  │
        │  • Schema validation (JSON structure, enums)     │
        │  • Narrative fidelity check (LLM-based)          │
        │  • Voice distinctness verification               │
        │  • Audio file integrity checks                   │
        │  • Output completeness validation                │
        │                                                  │
        │  ✗ FAIL → Sends feedback → Worker retries        │
        │  ✓ PASS → Pipeline continues                     │
        └─────────────────────────────────────────────────┘
```

### Agent Details

| Agent | Type | Role | Tools Used |
|-------|------|------|------------|
| **Orchestrator** | Controller | Runs pipeline, manages retries (max 2) | All agents |
| **ScriptWriter** | LLM Agent | Converts prose → structured audiobook JSON | GPT-4o-mini |
| **QAEvaluator** | LLM + Rules | Validates every stage (schema + narrative) | GPT-4o-mini + rule checks |
| **CastingDirector** | LLM Agent | Maps characters → TTS voices with rationale | GPT-4o-mini |
| **TTSProducer** | Tool Agent | Generates speech with emotion markup | OpenAI TTS API |
| **SFXMixEngineer** | Tool Agent | Creates SFX assets & mixes final audio | pydub |

### Self-Correcting Loop

```
Worker Agent produces output
    └─→ QA Evaluator checks it
        ├─ ✓ PASS → next stage
        └─ ✗ FAIL → feedback sent back → Worker retries (up to 2x)
```

**Example:** On first run, ScriptWriter used invalid emotions (`cautious`, `mysterious`). QA caught this and the ScriptWriter auto-corrected on retry using only valid emotions.

---

## Features

- **Multi-speaker TTS** — Distinct voices for narrator and each character
- **Emotion control** — 10 emotion types: neutral, happy, sad, angry, surprised, fearful, whispering, excited, tired, serious
- **Sound effects** — Rain, footsteps, door creaks, thunder, electrical hum
- **Background music** — Ambient suspense drone mixed under dialogue
- **Structured output** — JSON script + Markdown + audio files + manifest
- **Dry run mode** — Generate script only without TTS (saves API costs)
- **Self-correcting pipeline** — QA agent validates and triggers retries automatically

---

## Output Structure

```
output/
├── manifest.json                    # Pipeline metadata & file listing
├── script/
│   ├── audio_script.json            # Structured script (scenes, cast, timeline)
│   └── audio_script.md              # Human-readable version
├── audio/
│   ├── scene_01.mp3                 # Scene 1 — voice only
│   ├── scene_02.mp3                 # Scene 2 — voice only
│   ├── audiobook_final.mp3          # All scenes combined — voice only
│   ├── scene_01_full_mix.mp3        # Scene 1 — voice + SFX + BGM
│   ├── scene_02_full_mix.mp3        # Scene 2 — voice + SFX + BGM
│   └── audiobook_full_mix.mp3       # Final audiobook — fully mixed
├── prompts/
│   ├── script_prompt.md             # How the script was generated
│   └── casting_prompt.md            # Voice assignment rationale
│
agents/                              # Multi-agent system
├── __init__.py
├── base_agent.py                    # BaseAgent, LLMAgent, ToolAgent classes
├── script_writer.py                 # ScriptWriterAgent
├── qa_evaluator.py                  # QAEvaluatorAgent
├── casting_director.py              # CastingDirectorAgent
├── tts_producer.py                  # TTSProducerAgent
├── sfx_mix_engineer.py              # SFXMixEngineerAgent
└── orchestrator.py                  # OrchestratorAgent (pipeline controller)
│
sfx/                                 # Generated SFX assets
├── rain.wav
├── footsteps.wav
├── door.wav
├── hum.wav
├── thunder.wav
└── bgm_suspense.wav
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- OpenAI API key (for script generation + TTS)
- FFmpeg (for audio processing — [download](https://ffmpeg.org/download.html))

### Installation

```bash
git clone https://github.com/Sreenivasan2002/audiobook.git
cd audiobook

python -m venv venv

# Windows
.\venv\Scripts\Activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### Run the Pipeline

```bash
# Full pipeline — generates script + audio + SFX mix
python run_pipeline.py

# Dry run — generates script only (no API calls for TTS)
python run_pipeline.py --dry-run
```

### Legacy Scripts (single-file, no agents)

```bash
python generate_script.py           # Generate JSON script
python generate_audio.py            # OpenAI TTS
python generate_audio_elevenlabs.py # ElevenLabs TTS
python mix_audio_final.py           # Mix SFX/BGM
```

---

## Voice Mapping

| Character | Voice | Description |
|-----------|-------|-------------|
| Narrator | `nova` | Warm, professional female storytelling voice |
| Mira | `shimmer` | Soft, young female — cautious protagonist |
| Jonah | `onyx` | Deep, authoritative male — mysterious stranger |

Voice assignments are made by the **CastingDirector agent** using LLM reasoning based on character profiles.

---

## Emotion System

Emotions are applied via **text markup** before sending to OpenAI TTS:

| Emotion | Markup Applied |
|---------|---------------|
| `neutral` | No changes |
| `whispering` | `...text...` |
| `angry` / `excited` | `UPPERCASE` or `*emphasis*` |
| `fearful` / `sad` / `tired` | `...leading ellipsis` |
| `surprised` | Trailing `!` |
| `slow` pace | `. ` → `... ` |

---

## Audio Mix Levels

The final mix layers audio with these relative volumes (voice is dominant):

| Layer | Level | Purpose |
|-------|-------|---------|
| Voice dialogue | 0 dB (loudest) | Primary content |
| SFX effects | -12 dB | Footsteps, doors, thunder |
| Rain ambience | -18 dB | Background atmosphere |
| BGM drone | -22 dB | Subtle mood underscoring |

---

## Sample Input

The included `chapter.txt` contains **"The Copper Key — Chapter 3: Rain on Platform Nine"**, a ~1200 word mystery/fantasy scene featuring:
- A rainy train station at night
- Two characters: Mira (protagonist) and Jonah (mysterious stranger)
- Escalating tension with supernatural elements

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Agent Framework | Custom Python classes (`BaseAgent` → `LLMAgent` / `ToolAgent`) |
| Script Generation | OpenAI GPT-4o-mini |
| QA Evaluation | OpenAI GPT-4o-mini + rule-based schema checks |
| Text-to-Speech | OpenAI TTS (`tts-1` model) |
| Audio Processing | pydub |
| SFX Generation | pydub generators (WhiteNoise, Sine) |

---

## Known Limitations

1. OpenAI TTS has no direct emotion parameters — approximated via text markup
2. SFX are programmatically generated (sine waves, white noise) — not real recordings
3. BGM is a simple ambient drone — not composed music
4. Timestamps in the script are approximate
5. No automatic loudness normalization beyond `pydub.normalize()`

---

## License

For educational / assessment purposes.

## Author

**Sreenivasan**
