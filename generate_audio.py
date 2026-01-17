import json
import os
import time
from pathlib import Path
from openai import OpenAI
from pydub import AudioSegment
from dotenv import load_dotenv

# Load API keys from .env file
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    print("ERROR: OPENAI_API_KEY not found in .env file")
    exit(1)

# Voice mapping for each speaker
VOICE_MAP = {
    "spk_narrator": "nova",      # Warm female narrator
    "spk_mira": "shimmer",       # Young female
    "spk_jonah": "onyx",         # Deep male
}

INPUT_JSON = "output/script/audio_script.json"
OUTPUT_DIR = "output/audio"

# Initialize
client = OpenAI(api_key=OPENAI_API_KEY)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load script
with open(INPUT_JSON, "r", encoding="utf-8") as f:
    script = json.load(f)

print(f"Loaded script: {script['meta']['title']}")
print(f"Generating audio for {len(script['scenes'])} scenes...\n")

def apply_emotion_markup(text, emotion, delivery):
    """Apply simple text markup for emotion/delivery hints"""
    
    if delivery.get("pace") == "slow":
        text = text.replace(". ", "... ")
        text = text.replace(", ", "... ")
    
    if emotion == "whispering":
        text = f"...{text}..."
    elif emotion in ["excited", "angry"]:
        if delivery.get("volume") == "loud":
            text = text.upper()
        else:
            text = f"*{text}*"
    elif emotion in ["fearful", "sad", "tired"]:
        text = f"...{text}"
    elif emotion == "surprised":
        if not text.endswith("!"):
            text = text.rstrip(".") + "!"
    
    return text

def generate_line_audio(text, voice, output_path):
    """Generate TTS audio for a single line"""
    try:
        response = client.audio.speech.create(
            model="tts-1",
            voice=voice,
            input=text,
            response_format="mp3"
        )
        
        with open(output_path, "wb") as f:
            f.write(response.content)
        
        return True
    except Exception as e:
        print(f"  ERROR: {e}")
        return False

# Process each scene
for scene in script["scenes"]:
    scene_id = scene["scene_id"]
    print(f"=== Processing {scene_id}: {scene['setting']} ===")
    
    scene_clips = []
    temp_files = []
    
    for i, event in enumerate(scene["timeline"]):
        if event["event_type"] == "line":
            speaker_id = event["speaker_id"]
            text = event["text"]
            emotion = event.get("emotion", "neutral")
            delivery = event.get("delivery", {})
            
            voice = VOICE_MAP.get(speaker_id)
            if not voice:
                print(f"  Skipping unknown speaker: {speaker_id}")
                continue
            
            marked_text = apply_emotion_markup(text, emotion, delivery)
            
            temp_path = Path(OUTPUT_DIR) / f"temp_{scene_id}_{i}.mp3"
            print(f"  [{speaker_id}] ({emotion}): {text[:50]}...")
            
            if generate_line_audio(marked_text, voice, temp_path):
                scene_clips.append(temp_path)
                temp_files.append(temp_path)
            
            time.sleep(0.5)
        
        elif event["event_type"] == "pause":
            pause_ms = event.get("delivery", {}).get("pause_after_ms", 500)
            print(f"  [pause]: {pause_ms}ms")
    
    # Concatenate scene audio
    if scene_clips:
        print(f"\n  Combining {len(scene_clips)} clips...")
        combined = AudioSegment.empty()
        
        for clip_path in scene_clips:
            clip = AudioSegment.from_mp3(clip_path)
            combined += clip
            combined += AudioSegment.silent(duration=300)
        
        scene_output = Path(OUTPUT_DIR) / f"{scene_id}.mp3"
        combined.export(str(scene_output), format="mp3")
        print(f"  Saved: {scene_output}")
        print(f"  Duration: {len(combined)/1000:.1f} seconds\n")
        
        for temp in temp_files:
            try:
                os.remove(temp)
            except:
                pass

# Combine all scenes into final audiobook
print("=== Creating final audiobook ===")
all_scenes = []

for scene in script["scenes"]:
    scene_file = Path(OUTPUT_DIR) / f"{scene['scene_id']}.mp3"
    if scene_file.exists():
        all_scenes.append(AudioSegment.from_mp3(scene_file))

if all_scenes:
    final_audio = AudioSegment.empty()
    for i, scene_audio in enumerate(all_scenes):
        final_audio += scene_audio
        if i < len(all_scenes) - 1:
            final_audio += AudioSegment.silent(duration=1000)
    
    final_output = Path(OUTPUT_DIR) / "audiobook_final.mp3"
    final_audio.export(str(final_output), format="mp3")
    print(f"Final audiobook saved: {final_output}")
    print(f"Total duration: {len(final_audio)/1000:.1f} seconds")
else:
    print("No scene audio found!")

print("\nDone!")