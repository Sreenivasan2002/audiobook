import json
import os
from pathlib import Path
from pydub import AudioSegment
from pydub.generators import WhiteNoise, Sine
import random
from agents.base_agent import ToolAgent


class SFXMixEngineerAgent(ToolAgent):
    """
    Generates SFX/BGM assets and mixes them with voice audio.
    Reads timeline SFX cues from audio_script.json to place effects at correct timestamps.
    """

    def __init__(self):
        super().__init__("SFXMixEngineer")
        self.sfx_dir = Path("sfx")
        self.sfx_dir.mkdir(exist_ok=True)
        self.output_dir = Path("output/audio")

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            script: dict - full audio_script.json
        """
        script = input_data["script"]

        # Step 1: Generate SFX assets
        self.log("Generating SFX assets...")
        self._generate_all_sfx()

        # Step 2: Mix each scene
        self.log("Mixing scenes with SFX/BGM...")
        mixed_files = []

        for scene in script["scenes"]:
            scene_id = scene["scene_id"]
            voice_path = self.output_dir / f"{scene_id}.mp3"

            if not voice_path.exists():
                self.log(f"  Skipping {scene_id} - no voice audio found")
                continue

            output_path = self.output_dir / f"{scene_id}_full_mix.mp3"
            self.log(f"  Mixing {scene_id}...")
            duration = self._mix_scene(voice_path, scene, output_path)
            mixed_files.append(str(output_path))
            self.log(f"  Saved: {output_path} ({duration/1000:.1f}s)")

        # Step 3: Combine mixed scenes into final
        if mixed_files:
            self.log("Creating final mixed audiobook...")
            final = AudioSegment.empty()
            for fp in mixed_files:
                final += AudioSegment.from_mp3(fp)
            final_path = self.output_dir / "audiobook_full_mix.mp3"
            final.export(str(final_path), format="mp3")
            mixed_files.append(str(final_path))
            self.log(f"Final: {final_path} ({len(final)/1000:.1f}s)")

        self.output = {
            "mixed_files": mixed_files,
            "sfx_generated": list(self.sfx_dir.glob("*.wav")),
            "status": "success",
        }
        return self.output

    # ── SFX generation ─────────────────────────────────────────────

    def _generate_all_sfx(self):
        generators = {
            "rain": (self._gen_rain, 10000),
            "footsteps": (self._gen_footsteps, 3000),
            "door": (self._gen_door, 1500),
            "hum": (self._gen_hum, 5000),
            "thunder": (self._gen_thunder, 4000),
            "bgm_suspense": (self._gen_bgm, 60000),
        }
        for name, (gen_fn, dur) in generators.items():
            path = self.sfx_dir / f"{name}.wav"
            self.log(f"  Creating {name}.wav")
            audio = gen_fn(dur)
            audio.export(str(path), format="wav")

    def _gen_rain(self, duration_ms=10000):
        heavy = WhiteNoise().to_audio_segment(duration=duration_ms).low_pass_filter(3000) - 12
        light = WhiteNoise().to_audio_segment(duration=duration_ms).low_pass_filter(5000) - 18
        return heavy.overlay(light).fade_in(1000).fade_out(1000)

    def _gen_footsteps(self, duration_ms=3000):
        result = AudioSegment.silent(duration=duration_ms)
        for i in range(0, duration_ms - 300, 450):
            step = WhiteNoise().to_audio_segment(duration=80) - 8
            step = step.fade_in(5).fade_out(40)
            thump = Sine(100).to_audio_segment(duration=60) - 12
            thump = thump.fade_out(40)
            combined = step.overlay(thump)
            result = result.overlay(combined, position=i + random.randint(-20, 20))
        return result

    def _gen_door(self, duration_ms=1500):
        thump = Sine(60).to_audio_segment(duration=150) - 3
        thump = thump.fade_in(5).fade_out(100)
        resonance = Sine(120).to_audio_segment(duration=300) - 10
        resonance = resonance.fade_out(250)
        noise = WhiteNoise().to_audio_segment(duration=100) - 8
        noise = noise.fade_in(5).fade_out(80)
        door = thump.overlay(noise).overlay(resonance)
        return door + AudioSegment.silent(duration=duration_ms - len(door))

    def _gen_hum(self, duration_ms=5000):
        hum = Sine(60).to_audio_segment(duration=duration_ms) - 15
        h2 = Sine(120).to_audio_segment(duration=duration_ms) - 20
        h3 = Sine(180).to_audio_segment(duration=duration_ms) - 25
        return hum.overlay(h2).overlay(h3).fade_in(500).fade_out(500)

    def _gen_thunder(self, duration_ms=4000):
        rumble = WhiteNoise().to_audio_segment(duration=duration_ms).low_pass_filter(500) - 8
        rumble = rumble.fade_in(100).fade_out(2000)
        bass = Sine(35).to_audio_segment(duration=duration_ms) - 10
        bass = bass.fade_in(50).fade_out(1500)
        return rumble.overlay(bass)

    def _gen_bgm(self, duration_ms=60000):
        d1 = Sine(55).to_audio_segment(duration=duration_ms) - 22
        d2 = Sine(82).to_audio_segment(duration=duration_ms) - 25
        d3 = Sine(110).to_audio_segment(duration=duration_ms) - 28
        bgm = d1.overlay(d2).overlay(d3)
        texture = WhiteNoise().to_audio_segment(duration=duration_ms).low_pass_filter(200) - 35
        return bgm.overlay(texture).fade_in(2000).fade_out(2000)

    # ── Mixing ─────────────────────────────────────────────────────

    def _mix_scene(self, voice_path: Path, scene_data: dict, output_path: Path) -> int:
        voice = AudioSegment.from_mp3(str(voice_path))
        duration = len(voice)

        # BGM
        bgm = AudioSegment.from_wav(str(self.sfx_dir / "bgm_suspense.wav"))
        while len(bgm) < duration + 2000:
            bgm = bgm + bgm
        bgm = bgm[:duration + 2000] - 22
        bgm = bgm.fade_in(1000).fade_out(1000)

        # Ambient
        ambient = AudioSegment.silent(duration=duration + 2000)
        ambience_desc = scene_data.get("ambience", {}).get("description", "").lower()
        if "rain" in ambience_desc:
            rain = AudioSegment.from_wav(str(self.sfx_dir / "rain.wav"))
            while len(rain) < duration + 2000:
                rain = rain + rain
            rain = rain[:duration + 2000] - 18
            ambient = ambient.overlay(rain)
            self.log(f"    + Rain ambience")

        # SFX events
        sfx_track = AudioSegment.silent(duration=duration + 2000)
        for event in scene_data["timeline"]:
            sfx_name = event.get("sfx", {}).get("name", "")
            if not sfx_name or "rain" in sfx_name.lower():
                continue
            t = event.get("t", 0)
            pos_ms = int(t * 1000)
            sfx_file = self._resolve_sfx(sfx_name)
            if sfx_file and sfx_file.exists() and pos_ms < duration:
                sfx = AudioSegment.from_wav(str(sfx_file)) - 12
                sfx_track = sfx_track.overlay(sfx, position=pos_ms)
                self.log(f"    + {sfx_name} at {t}s")

        # Final mix
        final = bgm.overlay(ambient).overlay(sfx_track)
        voice_padded = AudioSegment.silent(duration=1000) + voice + AudioSegment.silent(duration=1000)
        final = final.overlay(voice_padded)
        final = final.normalize()
        final.export(str(output_path), format="mp3")
        return len(final)

    def _resolve_sfx(self, name: str) -> Path | None:
        name_lower = name.lower()
        if "footstep" in name_lower:
            return self.sfx_dir / "footsteps.wav"
        elif "door" in name_lower:
            return self.sfx_dir / "door.wav"
        elif "hum" in name_lower:
            return self.sfx_dir / "hum.wav"
        elif "thunder" in name_lower:
            return self.sfx_dir / "thunder.wav"
        return None
