import json
import os
from pathlib import Path
from pydub import AudioSegment
from pydub.generators import WhiteNoise, Sine
import random

# === CONFIG ===
INPUT_JSON = "output/script/audio_script.json"
SFX_DIR = "sfx"
OUTPUT_DIR = "output/audio"

os.makedirs(SFX_DIR, exist_ok=True)

print("=== Enhanced Audio Mixer with SFX & BGM ===\n")

# === GENERATE BETTER SFX ===
print("Generating enhanced SFX...")

def generate_rain(duration_ms=10000):
    """Generate rain sound - layered white noise"""
    # Heavy rain layer
    heavy = WhiteNoise().to_audio_segment(duration=duration_ms)
    heavy = heavy.low_pass_filter(3000)  # Filter to sound more natural
    heavy = heavy - 12
    
    # Light rain layer
    light = WhiteNoise().to_audio_segment(duration=duration_ms)
    light = light.low_pass_filter(5000)
    light = light - 18
    
    rain = heavy.overlay(light)
    rain = rain.fade_in(1000).fade_out(1000)
    return rain

def generate_footsteps(duration_ms=3000):
    """Generate footstep sounds"""
    footsteps = AudioSegment.silent(duration=duration_ms)
    
    for i in range(0, duration_ms - 300, 450):
        # Create step sound
        step = WhiteNoise().to_audio_segment(duration=80) - 8
        step = step.fade_in(5).fade_out(40)
        
        # Add low thump
        thump = Sine(100).to_audio_segment(duration=60) - 12
        thump = thump.fade_out(40)
        
        combined_step = step.overlay(thump)
        footsteps = footsteps.overlay(combined_step, position=i + random.randint(-20, 20))
    
    return footsteps

def generate_door(duration_ms=1500):
    """Generate door slam sound"""
    # Impact thump
    thump = Sine(60).to_audio_segment(duration=150) - 3
    thump = thump.fade_in(5).fade_out(100)
    
    # Wood resonance
    resonance = Sine(120).to_audio_segment(duration=300) - 10
    resonance = resonance.fade_out(250)
    
    # Noise burst
    noise = WhiteNoise().to_audio_segment(duration=100) - 8
    noise = noise.fade_in(5).fade_out(80)
    
    door = thump.overlay(noise).overlay(resonance)
    door = door + AudioSegment.silent(duration=duration_ms - len(door))
    return door

def generate_hum(duration_ms=5000):
    """Generate electrical hum"""
    # Base 60Hz hum
    hum = Sine(60).to_audio_segment(duration=duration_ms) - 15
    # Harmonics
    hum2 = Sine(120).to_audio_segment(duration=duration_ms) - 20
    hum3 = Sine(180).to_audio_segment(duration=duration_ms) - 25
    
    combined = hum.overlay(hum2).overlay(hum3)
    combined = combined.fade_in(500).fade_out(500)
    return combined

def generate_thunder(duration_ms=4000):
    """Generate thunder rumble"""
    # Main rumble
    rumble = WhiteNoise().to_audio_segment(duration=duration_ms) - 8
    rumble = rumble.low_pass_filter(500)
    rumble = rumble.fade_in(100).fade_out(2000)
    
    # Deep bass
    bass = Sine(35).to_audio_segment(duration=duration_ms) - 10
    bass = bass.fade_in(50).fade_out(1500)
    
    thunder = rumble.overlay(bass)
    return thunder

def generate_bgm(duration_ms=60000):
    """Generate ambient background music - dark, suspenseful drone"""
    # Base drone
    drone1 = Sine(55).to_audio_segment(duration=duration_ms) - 22  # Low A
    drone2 = Sine(82).to_audio_segment(duration=duration_ms) - 25  # Low E
    drone3 = Sine(110).to_audio_segment(duration=duration_ms) - 28  # A
    
    # Combine for chord
    bgm = drone1.overlay(drone2).overlay(drone3)
    
    # Add subtle movement with slight noise
    texture = WhiteNoise().to_audio_segment(duration=duration_ms) - 35
    texture = texture.low_pass_filter(200)
    
    bgm = bgm.overlay(texture)
    bgm = bgm.fade_in(2000).fade_out(2000)
    return bgm

# Generate all SFX
sfx_generators = {
    "rain": (generate_rain, 10000),
    "footsteps": (generate_footsteps, 3000),
    "door": (generate_door, 1500),
    "hum": (generate_hum, 5000),
    "thunder": (generate_thunder, 4000),
    "bgm_suspense": (generate_bgm, 60000),
}

print("Generating SFX files...")
for name, (generator, duration) in sfx_generators.items():
    sfx_path = Path(SFX_DIR) / f"{name}.wav"
    print(f"  Creating: {name}.wav")
    sfx = generator(duration)
    sfx.export(str(sfx_path), format="wav")
    
print(f"\nSFX saved to {SFX_DIR}/\n")

# === LOAD SCRIPT ===
with open(INPUT_JSON, "r", encoding="utf-8") as f:
    script = json.load(f)

# === MIX FUNCTION ===
def mix_scene_with_sfx(voice_audio_path, scene_data, output_path):
    """Mix voice audio with SFX and BGM"""
    
    # Load voice audio
    voice = AudioSegment.from_mp3(voice_audio_path)
    duration = len(voice)
    
    # Create BGM track (loop to fit duration)
    bgm = AudioSegment.from_wav(Path(SFX_DIR) / "bgm_suspense.wav")
    while len(bgm) < duration + 2000:
        bgm = bgm + bgm
    bgm = bgm[:duration + 2000]
    bgm = bgm - 8  # Lower BGM volume
    bgm = bgm.fade_in(1000).fade_out(1000)
    
    # Create ambient layer (rain if applicable)
    ambience_desc = scene_data.get("ambience", {}).get("description", "").lower()
    ambient = AudioSegment.silent(duration=duration + 2000)
    
    if "rain" in ambience_desc:
        rain = AudioSegment.from_wav(Path(SFX_DIR) / "rain.wav")
        while len(rain) < duration + 2000:
            rain = rain + rain
        rain = rain[:duration + 2000]
        rain = rain - 6  # Audible rain volume
        ambient = ambient.overlay(rain)
        print(f"    + Rain ambience")
    
    # Add SFX events
    sfx_track = AudioSegment.silent(duration=duration + 2000)
    
    for event in scene_data["timeline"]:
        sfx_name = event.get("sfx", {}).get("name", "")
        if sfx_name:
            t = event.get("t", 0)
            position_ms = int(t * 1000)
            
            # Load appropriate SFX
            sfx_file = None
            if "rain" in sfx_name.lower():
                continue  # Rain is in ambient
            elif "footstep" in sfx_name.lower():
                sfx_file = Path(SFX_DIR) / "footsteps.wav"
            elif "door" in sfx_name.lower():
                sfx_file = Path(SFX_DIR) / "door.wav"
            elif "hum" in sfx_name.lower():
                sfx_file = Path(SFX_DIR) / "hum.wav"
            elif "thunder" in sfx_name.lower():
                sfx_file = Path(SFX_DIR) / "thunder.wav"
            
            if sfx_file and sfx_file.exists():
                sfx = AudioSegment.from_wav(sfx_file)
                sfx = sfx - 3  # Audible SFX volume
                if position_ms < duration:
                    sfx_track = sfx_track.overlay(sfx, position=position_ms)
                    print(f"    + {sfx_name} at {t}s")
    
    # === FINAL MIX ===
    # Start with BGM (lowest layer)
    final_mix = bgm
    
    # Add ambient
    final_mix = final_mix.overlay(ambient)
    
    # Add SFX
    final_mix = final_mix.overlay(sfx_track)
    
    # Add voice on top (loudest)
    # Duck the background when voice plays
    voice_padded = AudioSegment.silent(duration=1000) + voice + AudioSegment.silent(duration=1000)
    final_mix = final_mix.overlay(voice_padded)
    
    # Normalize
    final_mix = final_mix.normalize()
    
    # Export
    final_mix.export(output_path, format="mp3")
    return len(final_mix)

# === PROCESS OPENAI AUDIO ===
print("=== Mixing OpenAI TTS with SFX/BGM ===\n")

openai_mixed_scenes = []
for scene in script["scenes"]:
    scene_id = scene["scene_id"]
    voice_path = Path(OUTPUT_DIR) / f"{scene_id}.mp3"
    output_path = Path(OUTPUT_DIR) / f"{scene_id}_full_mix.mp3"
    
    if voice_path.exists():
        print(f"Processing {scene_id}...")
        duration = mix_scene_with_sfx(voice_path, scene, output_path)
        print(f"    Saved: {output_path} ({duration/1000:.1f}s)\n")
        openai_mixed_scenes.append(output_path)

# Combine OpenAI scenes
if openai_mixed_scenes:
    print("Creating final OpenAI mixed audiobook...")
    final = AudioSegment.empty()
    for scene_path in openai_mixed_scenes:
        final += AudioSegment.from_mp3(scene_path)
    
    final_path = Path(OUTPUT_DIR) / "audiobook_openai_full_mix.mp3"
    final.export(str(final_path), format="mp3")
    print(f"Saved: {final_path} ({len(final)/1000:.1f}s)\n")

# === PROCESS ELEVENLABS AUDIO ===
elevenlabs_dir = Path(OUTPUT_DIR) / "elevenlabs"
if elevenlabs_dir.exists():
    print("=== Mixing ElevenLabs TTS with SFX/BGM ===\n")
    
    elevenlabs_mixed_scenes = []
    for scene in script["scenes"]:
        scene_id = scene["scene_id"]
        voice_path = elevenlabs_dir / f"{scene_id}.mp3"
        output_path = elevenlabs_dir / f"{scene_id}_full_mix.mp3"
        
        if voice_path.exists():
            print(f"Processing {scene_id}...")
            duration = mix_scene_with_sfx(voice_path, scene, output_path)
            print(f"    Saved: {output_path} ({duration/1000:.1f}s)\n")
            elevenlabs_mixed_scenes.append(output_path)
    
    # Combine ElevenLabs scenes
    if elevenlabs_mixed_scenes:
        print("Creating final ElevenLabs mixed audiobook...")
        final = AudioSegment.empty()
        for scene_path in elevenlabs_mixed_scenes:
            final += AudioSegment.from_mp3(scene_path)
        
        final_path = elevenlabs_dir / "audiobook_elevenlabs_full_mix.mp3"
        final.export(str(final_path), format="mp3")
        print(f"Saved: {final_path} ({len(final)/1000:.1f}s)\n")

print("=== Mixing Complete ===")
print("\nFinal audio files with SFX/BGM:")
print("  - output/audio/audiobook_openai_full_mix.mp3")
print("  - output/audio/elevenlabs/audiobook_elevenlabs_full_mix.mp3")