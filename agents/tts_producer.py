import json
import os
import time
from pathlib import Path
from openai import OpenAI
from pydub import AudioSegment
from dotenv import load_dotenv
from agents.base_agent import ToolAgent

load_dotenv(override=True)


class TTSProducerAgent(ToolAgent):
    """
    Takes audio_script.json + voice_map and generates TTS audio for each scene.
    Applies emotion markup to text before sending to TTS API.
    """

    def __init__(self):
        super().__init__("TTSProducer")
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in .env")
        self.client = OpenAI(api_key=api_key)
        self.output_dir = Path("output/audio")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            script: dict - full audio_script.json
            voice_map: dict - speaker_id -> voice name
        """
        script = input_data["script"]
        voice_map = input_data["voice_map"]

        self.log(f"Generating TTS for {len(script['scenes'])} scenes")
        generated_files = []
        scene_durations = {}

        for scene in script["scenes"]:
            scene_id = scene["scene_id"]
            self.log(f"Processing {scene_id}: {scene['setting']}")

            scene_clips = []
            temp_files = []

            for i, event in enumerate(scene["timeline"]):
                if event["event_type"] != "line":
                    continue

                speaker_id = event["speaker_id"]
                text = event["text"]
                emotion = event.get("emotion", "neutral")
                delivery = event.get("delivery", {})
                voice = voice_map.get(speaker_id)

                if not voice:
                    self.log(f"  Skipping unknown speaker: {speaker_id}")
                    continue

                marked_text = self._apply_emotion_markup(text, emotion, delivery)
                temp_path = self.output_dir / f"temp_{scene_id}_{i}.mp3"

                self.log(f"  [{speaker_id}] ({emotion}): {text[:50]}...")

                if self._generate_line(marked_text, voice, temp_path):
                    scene_clips.append(temp_path)
                    temp_files.append(temp_path)

                time.sleep(0.5)

            # Concatenate scene
            if scene_clips:
                self.log(f"  Combining {len(scene_clips)} clips...")
                combined = AudioSegment.empty()
                for clip_path in scene_clips:
                    clip = AudioSegment.from_mp3(str(clip_path))
                    combined += clip
                    combined += AudioSegment.silent(duration=300)

                scene_output = self.output_dir / f"{scene_id}.mp3"
                combined.export(str(scene_output), format="mp3")
                generated_files.append(str(scene_output))
                scene_durations[scene_id] = len(combined) / 1000
                self.log(f"  Saved: {scene_output} ({len(combined)/1000:.1f}s)")

                for temp in temp_files:
                    try:
                        os.remove(temp)
                    except OSError:
                        pass

        # Combine all scenes
        if generated_files:
            self.log("Creating final audiobook...")
            all_scenes = []
            for f in generated_files:
                all_scenes.append(AudioSegment.from_mp3(f))

            final = AudioSegment.empty()
            for i, scene_audio in enumerate(all_scenes):
                final += scene_audio
                if i < len(all_scenes) - 1:
                    final += AudioSegment.silent(duration=1000)

            final_path = self.output_dir / "audiobook_final.mp3"
            final.export(str(final_path), format="mp3")
            generated_files.append(str(final_path))
            self.log(f"Final audiobook: {final_path} ({len(final)/1000:.1f}s)")

        self.output = {
            "generated_files": generated_files,
            "scene_durations": scene_durations,
            "status": "success",
        }
        return self.output

    def _apply_emotion_markup(self, text: str, emotion: str, delivery: dict) -> str:
        if delivery.get("pace") == "slow":
            text = text.replace(". ", "... ").replace(", ", "... ")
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

    def _generate_line(self, text: str, voice: str, output_path: Path) -> bool:
        try:
            response = self.client.audio.speech.create(
                model="tts-1",
                voice=voice,
                input=text,
                response_format="mp3",
            )
            with open(output_path, "wb") as f:
                f.write(response.content)
            return True
        except Exception as e:
            self.log(f"  TTS ERROR: {e}")
            return False
