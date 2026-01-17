# Voice Casting & Mapping

## Purpose
This document explains how voices were selected and mapped for each character in the audiobook.

## TTS Provider
- Provider: OpenAI
- Model: tts-1
- Available Voices: alloy, echo, fable, nova, onyx, shimmer

## Voice Selection Criteria

### Narrator (spk_narrator)
- **Voice:** nova
- **Reasoning:** Nova has a warm, clear female voice ideal for storytelling. It provides a neutral yet engaging tone that carries narration without overshadowing character dialogue.
- **Profile:** Adult female, medium pace, warm storytelling tone

### Mira (spk_mira)
- **Voice:** shimmer
- **Reasoning:** Shimmer has a lighter, younger-sounding female voice that fits Mira's character as a teen protagonist. It conveys vulnerability and determination.
- **Profile:** Teen female, cautious tone, medium pace

### Jonah (spk_jonah)
- **Voice:** onyx
- **Reasoning:** Onyx provides a deep, resonant male voice that suits Jonah's mysterious and calm demeanor. It creates contrast with Mira's voice.
- **Profile:** Adult male, mysterious tone, medium pace

## Voice Mapping Table

| Speaker ID | Character | Voice | Age | Gender | Tone |
|------------|-----------|-------|-----|--------|------|
| spk_narrator | Narrator | nova | adult | female | warm storytelling |
| spk_mira | Mira | shimmer | teen | female | cautious, determined |
| spk_jonah | Jonah | onyx | adult | male | mysterious, calm |

## Emotion Handling

OpenAI TTS does not support direct emotion control. Emotions are approximated via text markup:

| Emotion | Technique |
|---------|-----------|
| neutral | No modification |
| whispering | Add ellipses: `...text...` |
| excited/angry | CAPS for loud, `*text*` for emphasis |
| fearful/sad/tired | Leading ellipsis: `...text` |
| surprised | Add exclamation mark |

## Voice Distinctiveness

The three voices are clearly distinct:
- **nova** (narrator): Mid-range female, professional
- **shimmer** (Mira): Higher female, youthful
- **onyx** (Jonah): Low male, authoritative

This ensures listeners can easily identify who is speaking without explicit attribution.