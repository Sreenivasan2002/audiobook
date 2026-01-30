import json
import os
from pathlib import Path
from agents.base_agent import BaseAgent
from agents.script_writer import ScriptWriterAgent
from agents.qa_evaluator import QAEvaluatorAgent
from agents.casting_director import CastingDirectorAgent
from agents.tts_producer import TTSProducerAgent
from agents.sfx_mix_engineer import SFXMixEngineerAgent


class OrchestratorAgent(BaseAgent):
    """
    Runs the full audiobook pipeline with QA evaluation after each stage.
    Implements retry loops: if QA fails, the worker agent re-runs with feedback.

    Pipeline:
        1. ScriptWriter  -> QA (script)
        2. CastingDirector -> QA (casting)
        3. TTSProducer   -> QA (tts)
        4. SFXMixEngineer
        5. Final QA + manifest/output generation
    """

    MAX_RETRIES = 2

    def __init__(self):
        super().__init__("Orchestrator")

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            chapter_text: str
            title: str
            chapter_id: str
            target_duration: int
            dry_run: bool - if True, only generate script (no audio)
        """
        chapter_text = input_data["chapter_text"]
        title = input_data.get("title", "Untitled")
        chapter_id = input_data.get("chapter_id", "chapter_01")
        target_duration = input_data.get("target_duration", 180)
        dry_run = input_data.get("dry_run", False)

        self.log(f"=== Starting Audiobook Pipeline ===")
        self.log(f"Title: {title} | Dry run: {dry_run}")

        qa = QAEvaluatorAgent()
        results = {}

        # ── Stage 1: Script Generation ─────────────────────────────
        self.log("\n>>> STAGE 1: Script Generation")
        writer = ScriptWriterAgent()
        script_input = {
            "chapter_text": chapter_text,
            "title": title,
            "chapter_id": chapter_id,
            "target_duration": target_duration,
            "feedback": None,
        }

        script_result = None
        for attempt in range(self.MAX_RETRIES + 1):
            script_result = writer.run(script_input)
            qa_result = qa.run({
                "stage": "script",
                "data": script_result["script"],
                "chapter_text": chapter_text,
            })
            if qa_result["passed"]:
                self.log("Script QA: PASSED")
                break
            else:
                self.log(f"Script QA: FAILED (attempt {attempt + 1})")
                self.log(f"Feedback: {qa_result['feedback']}")
                script_input["feedback"] = qa_result["feedback"]

        script_data = script_result["script"]
        results["script"] = script_data

        # Save script outputs
        os.makedirs("output/script", exist_ok=True)
        with open("output/script/audio_script.json", "w", encoding="utf-8") as f:
            json.dump(script_data, f, indent=2, ensure_ascii=False)

        self._write_script_md(script_data)
        self._write_script_prompt(chapter_text, title)

        if dry_run:
            self.log("\n=== DRY RUN COMPLETE (script only) ===")
            self._write_manifest(script_data, {}, [], dry_run=True)
            self.output = {"status": "dry_run_complete", "results": results}
            return self.output

        # ── Stage 2: Casting ───────────────────────────────────────
        self.log("\n>>> STAGE 2: Casting")
        caster = CastingDirectorAgent()
        cast_input = {"script": script_data, "feedback": None}

        cast_result = None
        for attempt in range(self.MAX_RETRIES + 1):
            cast_result = caster.run(cast_input)
            qa_result = qa.run({"stage": "casting", "data": cast_result})
            if qa_result["passed"]:
                self.log("Casting QA: PASSED")
                break
            else:
                self.log(f"Casting QA: FAILED (attempt {attempt + 1})")
                cast_input["feedback"] = qa_result["feedback"]

        voice_map = cast_result["voice_map"]
        results["casting"] = cast_result

        # ── Stage 3: TTS Generation ───────────────────────────────
        self.log("\n>>> STAGE 3: TTS Generation")
        tts = TTSProducerAgent()
        tts_result = tts.run({"script": script_data, "voice_map": voice_map})

        qa_result = qa.run({"stage": "tts", "data": tts_result})
        if qa_result["passed"]:
            self.log("TTS QA: PASSED")
        else:
            self.log(f"TTS QA: FAILED - {qa_result['feedback']}")

        results["tts"] = tts_result

        # ── Stage 4: SFX/BGM Mixing ───────────────────────────────
        self.log("\n>>> STAGE 4: SFX/BGM Mixing")
        mixer = SFXMixEngineerAgent()
        mix_result = mixer.run({"script": script_data})
        results["mix"] = mix_result

        # ── Stage 5: Final QA + Manifest ───────────────────────────
        self.log("\n>>> STAGE 5: Final Assembly")
        all_files = tts_result.get("generated_files", []) + mix_result.get("mixed_files", [])
        self._write_manifest(script_data, voice_map, all_files)

        final_qa = qa.run({"stage": "final", "data": {}})
        if final_qa["passed"]:
            self.log("Final QA: PASSED")
        else:
            self.log(f"Final QA: {final_qa['feedback']}")

        results["final_qa"] = final_qa

        self.log("\n=== PIPELINE COMPLETE ===")
        self.output = {"status": "complete", "results": results}
        return self.output

    # ── Output helpers ─────────────────────────────────────────────

    def _write_script_md(self, script: dict):
        lines = [f"# {script['meta']['title']}\n"]
        lines.append(f"**Chapter:** {script['meta']['chapter_id']}\n")
        lines.append("## Cast\n")
        for member in script.get("cast", []):
            vp = member.get("voice_profile", {})
            lines.append(f"- **{member['name']}** ({member['type']}): {vp.get('tone', '')} | {vp.get('age', '')} {vp.get('gender_presentation', '')}")
        lines.append("")
        for scene in script.get("scenes", []):
            lines.append(f"## {scene['scene_id']}: {scene['setting']}\n")
            lines.append(f"*Ambience: {scene.get('ambience', {}).get('description', '')}*\n")
            for event in scene.get("timeline", []):
                if event["event_type"] == "line":
                    lines.append(f"**{event['speaker_id']}** *({event.get('emotion', '')})* : {event['text']}\n")
                elif event["event_type"] == "sfx":
                    sfx = event.get("sfx", {})
                    lines.append(f"*[SFX: {sfx.get('name', '')} - {sfx.get('description', '')}]*\n")
                elif event["event_type"] == "pause":
                    lines.append(f"*[pause]*\n")
        with open("output/script/audio_script.md", "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def _write_script_prompt(self, chapter_text: str, title: str):
        os.makedirs("output/prompts", exist_ok=True)
        with open("output/prompts/script_prompt.md", "w", encoding="utf-8") as f:
            f.write("# Script Generation Prompt\n\n")
            f.write(f"**Title:** {title}\n\n")
            f.write("## System Prompt\n")
            f.write("You are a JSON generator. Output ONLY valid JSON. No markdown, no explanation.\n\n")
            f.write("## Approach\n")
            f.write("- The ScriptWriterAgent sends the chapter text to GPT-4o-mini\n")
            f.write("- It requests structured JSON following the audiobook schema\n")
            f.write("- The QAEvaluatorAgent validates the output (schema + narrative fidelity)\n")
            f.write("- If QA fails, the script is regenerated with feedback (up to 2 retries)\n\n")
            f.write(f"## Input Chapter (first 500 chars)\n```\n{chapter_text[:500]}\n```\n")

    def _write_manifest(self, script: dict, voice_map: dict, files: list, dry_run: bool = False):
        manifest = {
            "provider": "OpenAI",
            "model": "gpt-4o-mini (script) + tts-1 (audio)",
            "pipeline": "multi-agent (ScriptWriter, QAEvaluator, CastingDirector, TTSProducer, SFXMixEngineer, Orchestrator)",
            "cast_mapping": voice_map,
            "generated_files": [str(f) for f in files],
            "known_limitations": [
                "Emotion tags approximated via text markup (caps, pauses, punctuation)",
                "SFX generated programmatically (sine waves, white noise) - not real recordings",
                "BGM is a simple drone - not composed music",
                "No automatic loudness normalization beyond pydub normalize()",
            ],
            "dry_run": dry_run,
        }
        os.makedirs("output", exist_ok=True)
        with open("output/manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
