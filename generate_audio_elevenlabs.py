import json
import os
import time
from pathlib import Path
from pydub import AudioSegment
import requests
from dotenv import load_dotenv

# Load API keys from .env file
load_dotenv()
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

if not ELEVENLABS_API_KEY:
    print("ERROR: ELEVENLABS_API_KEY not found in .env file")
    print("Add this line to your .env file:")
    print("ELEVENLABS_API_KEY=your-key-here")
    exit(1)

# ElevenLabs voice IDs (using pre-made voices)
VOICE_MAP = {
    "spk_narrator": {
        "voice_id": "EXAVITQu4vr4xnSDxMaL",  # Bella - warm female
        "name": "Bella"
    },
    "spk_mira": {
        "voice_id": "jBpfuIE2acCO8z3wKNLl",  # Gigi - young female
        "name": "Gigi"
    },
    "spk_jonah": {
        "voice_id": "onwK4e9ZLuTAKqWW03F9",  # Daniel - deep male
        "name": "Daniel"
    }
}

# Emotion to voice settings mapping
EMOTION_SETTINGS = {
    "neutral": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0},
    "happy": {"stability": 0.4, "similarity_boost": 0.75, "style": 0.3},
    "sad": {"stability": 0.7, "similarity_boost": 0.75, "style": 0.2},
    "angry": {"stability": 0.3, "similarity_boost": 0.8, "style": 0.5},
    "surprised": {"stability": 0.3, "similarity_boost": 0.75, "style": 0.4},
    "fearful": {"stability": 0.6, "similarity_boost": 0.75, "style": 0.3},
    "whispering": {"stability": 0.8, "similarity_boost": 0.9, "style": 0.1},
    "excited": {"stability": 0.3, "similarity_boost": 0.75, "style": 0.5},
    "tired": {"stability": 0.8, "similarity_boost": 0.75, "style": 0.1},
    "serious": {"stability": 0.7, "similarity_boost": 0.8, "style": 0.2},
    "mysterious": {"stability": 0.6, "similarity_boost": 0.8, "style": 0.2},
    "cautious": {"stability": 0.6, "similarity_boost": 0.75, "style": 0.2},
}

INPUT_JSON = "output/script/audio_script.json"
OUTPUT_DIR = "output/audio/elevenlabs"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load script
with open(INPUT_JSON, "r", encoding="utf-8") as f:
    script = json.load(f)

print(f"=== ElevenLabs TTS Generator ===")
print(f"Title: {script['meta']['title']}")
print(f"Scenes: {len(script['scenes'])}\n")

def generate_speech(text, voice_id, emotion="neutral", output_path=None):
    """Generate speech using ElevenLabs API"""
    
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    
    settings = EMOTION_SETTINGS.get(emotion, EMOTION_SETTINGS["neutral"])
    
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY
    }
    
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": settings["stability"],
            "similarity_boost": settings["similarity_boost"],
            "style": settings["style"],
            "use_speaker_boost": True
        }
    }
    
    try:
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            if output_path:
                with open(output_path, "wb") as f:
                    f.write(response.content)
            return True
        else:
            print(f"  ERROR {response.status_code}: {response.text[:100]}")
            return False
            
    except Exception as e:
        print(f"  ERROR: {e}")
        return False

# Test API connection
print("Testing ElevenLabs API connection...")
test_url = "https://api.elevenlabs.io/v1/user"
test_response = requests.get(test_url, headers={"xi-api-key": ELEVENLABS_API_KEY})
if test_response.status_code == 200:
    user_data = test_response.json()
    print(f"Connected! Character quota: {user_data.get('subscription', {}).get('character_limit', 'N/A')}\n")
else:
    print(f"API Error: {test_response.status_code}")
    print("Check your API key and try again.")
    exit(1)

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
            
            voice_info = VOICE_MAP.get(speaker_id)
            if not voice_info:
                print(f"  Skipping unknown speaker: {speaker_id}")
                continue
            
            voice_id = voice_info["voice_id"]
            voice_name = voice_info["name"]
            
            temp_path = Path(OUTPUT_DIR) / f"temp_{scene_id}_{i}.mp3"
            print(f"  [{voice_name}] ({emotion}): {text[:50]}...")
            
            if generate_speech(text, voice_id, emotion, temp_path):
                scene_clips.append(temp_path)
                temp_files.append(temp_path)
            
            time.sleep(0.5)
    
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
print("=== Creating final ElevenLabs audiobook ===")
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
    
    final_output = Path(OUTPUT_DIR) / "audiobook_elevenlabs.mp3"
    final_audio.export(str(final_output), format="mp3")
    print(f"Final audiobook: {final_output}")
    print(f"Total duration: {len(final_audio)/1000:.1f} seconds")

print("\n=== ElevenLabs Generation Complete ===")