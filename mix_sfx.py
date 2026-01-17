import json
import os
from pathlib import Path
from pydub import AudioSegment
from pydub.generators import WhiteNoise, Sine
import random

# === CONFIG ===
INPUT_JSON = "output/script/audio_script.json"
AUDIO_DIR = "output/audio"
SFX_DIR = "sfx"
OUTPUT_DIR = "output/audio"

os.makedirs(SFX_DIR, exist_ok=True)

# Load script
with open(INPUT_JSON, "r", encoding="utf-8") as f:
    script = json.load(f)

print("=== SFX Generator & Mixer ===\n")

# === GENERATE BASIC SFX ===
print("Generating placeholder SFX...")

def generate_rain(duration_ms=5000):
    """Generate rain-like white noise"""
    noise = WhiteNoise().to_audio_segment(duration=duration_ms)
    # Lower volume and add slight fade
    rain = noise - 20  # reduce volume by 20dB
    rain = rain.fade_in(500).fade_out(500)
    return rain

def generate_footsteps(duration_ms=2000):
    """Generate footstep-like sounds"""
    footsteps = AudioSegment.silent(duration=duration_ms)
    step_sound = WhiteNoise().to_audio_segment(duration=100) - 15
    step_sound = step_sound.fade_in(10).fade_out(50)
    
    # Add steps at intervals
    for i in range(0, duration_ms - 200, 400):
        footsteps = footsteps.overlay(step_sound, position=i)
    return footsteps

def generate_door(duration_ms=1000):
    """Generate door creak/slam sound"""
    # Low frequency thump
    thump = Sine(80).to_audio_segment(duration=200) - 10
    thump = thump.fade_in(10).fade_out(100)
    
    # Add some noise
    noise = WhiteNoise().to_audio_segment(duration=300) - 25
    noise = noise.fade_in(10).fade_out(200)
    
    door = thump.overlay(noise)
    # Pad to duration
    door = door + AudioSegment.silent(duration=duration_ms - len(door))
    return door

def generate_hum(duration_ms=3000):
    """Generate electrical hum"""
    # 60Hz hum (electrical)
    hum = Sine(60).to_audio_segment(duration=duration_ms) - 25
    # Add harmonic
    hum2 = Sine(120).to_audio_segment(duration=duration_ms) - 30
    combined = hum.overlay(hum2)
    combined = combined.fade_in(500).fade_out(500)
    return combined

def generate_thunder(duration_ms=3000):
    """Generate thunder rumble"""
    thunder = WhiteNoise().to_audio_segment(duration=duration_ms) - 15
    # Low pass effect simulation - just use fade
    thunder = thunder.fade_in(200).fade_out(1500)
    # Add low tone
    rumble = Sine(40).to_audio_segment(duration=duration_ms) - 20
    rumble = rumble.fade_in(100).fade_out(1000)
    return thunder.overlay(rumble)

# Generate and save SFX
sfx_generators = {
    "rain": (generate_rain, 5000),
    "footsteps": (generate_footsteps, 2000),
    "door": (generate_door, 1000),
    "hum": (generate_hum, 3000),
    "thunder": (generate_thunder, 3000),
}

generated_sfx = {}
for name, (generator, duration) in sfx_generators.items():
    sfx_path = Path(SFX_DIR) / f"{name}.wav"
    if not sfx_path.exists():
        print(f"  Generating: {name}.wav")
        sfx = generator(duration)
        sfx.export(str(sfx_path), format="wav")
    else:
        print(f"  Found existing: {name}.wav")
    generated_sfx[name] = sfx_path

print(f"\nSFX files saved to: {SFX_DIR}/\n")

# === MIX SFX INTO SCENES ===
print("Mixing SFX into scene audio...\n")

def load_sfx(sfx_name):
    """Load SFX file by name"""
    # Check for exact match
    for ext in [".wav", ".mp3"]:
        path = Path(SFX_DIR) / f"{sfx_name}{ext}"
        if path.exists():
            return AudioSegment.from_file(str(path))
    
    # Check for partial match
    for name, path in generated_sfx.items():
        if name in sfx_name.lower():
            return AudioSegment.from_file(str(path))
    
    return None

for scene in script["scenes"]:
    scene_id = scene["scene_id"]
    scene_audio_path = Path(AUDIO_DIR) / f"{scene_id}.mp3"
    
    if not scene_audio_path.exists():
        print(f"Skipping {scene_id}: audio file not found")
        continue
    
    print(f"Processing {scene_id}...")
    
    # Load scene audio
    scene_audio = AudioSegment.from_mp3(scene_audio_path)
    scene_duration = len(scene_audio)
    
    # Create ambient background track
    ambience_desc = scene.get("ambience", {}).get("description", "").lower()
    ambient_track = AudioSegment.silent(duration=scene_duration)
    
    # Add rain ambience if mentioned
    if "rain" in ambience_desc:
        rain_sfx = load_sfx("rain")
        if rain_sfx:
            # Loop rain to cover entire scene
            looped_rain = rain_sfx
            while len(looped_rain) < scene_duration:
                looped_rain += rain_sfx
            looped_rain = looped_rain[:scene_duration]
            looped_rain = looped_rain - 15  # Lower volume
            ambient_track = ambient_track.overlay(looped_rain)
            print(f"  Added rain ambience")
    
    # Add SFX events from timeline
    for event in scene["timeline"]:
        if event["event_type"] == "sfx" or (event.get("sfx", {}).get("name")):
            sfx_info = event.get("sfx", {})
            sfx_name = sfx_info.get("name", "")
            
            if not sfx_name:
                continue
            
            sfx = load_sfx(sfx_name)
            if sfx:
                # Calculate position (approximate based on event time)
                t = event.get("t", 0)
                position_ms = int(t * 1000)
                
                # Ensure we don't exceed scene duration
                if position_ms < scene_duration:
                    sfx = sfx - 10  # Lower SFX volume
                    ambient_track = ambient_track.overlay(sfx, position=position_ms)
                    print(f"  Added {sfx_name} at {t}s")
    
    # Mix ambient/SFX with dialogue
    # Duck ambient under dialogue
    ambient_track = ambient_track - 8  # Further reduce ambient
    mixed = scene_audio.overlay(ambient_track)
    
    # Export mixed version
    output_path = Path(OUTPUT_DIR) / f"{scene_id}_mix.mp3"
    mixed.export(str(output_path), format="mp3")
    print(f"  Saved: {output_path}\n")

# === CREATE FINAL MIXED AUDIOBOOK ===
print("Creating final mixed audiobook...")

mixed_scenes = []
for scene in script["scenes"]:
    scene_id = scene["scene_id"]
    mixed_path = Path(OUTPUT_DIR) / f"{scene_id}_mix.mp3"
    if mixed_path.exists():
        mixed_scenes.append(AudioSegment.from_mp3(mixed_path))

if mixed_scenes:
    final_mixed = AudioSegment.empty()
    for i, scene_audio in enumerate(mixed_scenes):
        final_mixed += scene_audio
        if i < len(mixed_scenes) - 1:
            final_mixed += AudioSegment.silent(duration=1000)
    
    final_path = Path(OUTPUT_DIR) / "audiobook_final_mix.mp3"
    final_mixed.export(str(final_path), format="mp3")
    print(f"\nFinal mixed audiobook: {final_path}")
    print(f"Duration: {len(final_mixed)/1000:.1f} seconds")

print("\n=== SFX Mixing Complete ===")