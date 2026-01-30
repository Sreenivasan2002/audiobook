import json
from agents.base_agent import LLMAgent


VALID_EMOTIONS = {"neutral", "happy", "sad", "angry", "surprised", "fearful", "whispering", "excited", "tired", "serious"}
VALID_EVENT_TYPES = {"line", "sfx", "pause"}
VALID_PACES = {"slow", "medium", "fast"}
VALID_VOLUMES = {"soft", "normal", "loud"}
VALID_AGES = {"child", "teen", "adult", "elder"}
VALID_GENDERS = {"female", "male", "nonbinary", "ambiguous"}
VALID_TYPES = {"narrator", "character"}


class QAEvaluatorAgent(LLMAgent):
    """
    Evaluates the output of other agents. Uses both rule-based checks
    and LLM-based narrative/quality evaluation.

    Can evaluate: script, casting, tts, final_mix
    """

    def __init__(self, model: str = "gpt-4o-mini"):
        super().__init__("QAEvaluator", model)

    def run(self, input_data: dict) -> dict:
        """
        input_data:
            stage: str - which stage to evaluate ("script", "casting", "tts", "final")
            data: dict - the output to evaluate
            chapter_text: str | None - original chapter for narrative checks
        """
        stage = input_data["stage"]
        self.log(f"Evaluating stage: {stage}")

        if stage == "script":
            return self._evaluate_script(input_data)
        elif stage == "casting":
            return self._evaluate_casting(input_data)
        elif stage == "tts":
            return self._evaluate_tts(input_data)
        elif stage == "final":
            return self._evaluate_final(input_data)
        else:
            return {"passed": False, "errors": [f"Unknown stage: {stage}"]}

    # ── Script evaluation ──────────────────────────────────────────

    def _evaluate_script(self, input_data: dict) -> dict:
        script = input_data["data"]
        chapter_text = input_data.get("chapter_text", "")
        errors = []
        warnings = []

        # Rule-based checks
        errors += self._check_schema(script)
        errors += self._check_cast(script)
        errors += self._check_scenes(script)
        errors += self._check_timeline_integrity(script)

        # LLM-based narrative fidelity check
        if not errors and chapter_text:
            narrative_result = self._check_narrative_fidelity(script, chapter_text)
            if narrative_result.get("issues"):
                warnings += narrative_result["issues"]

        passed = len(errors) == 0
        self.output = {
            "passed": passed,
            "errors": errors,
            "warnings": warnings,
            "feedback": self._format_feedback(errors, warnings),
        }
        self.log(f"Result: {'PASS' if passed else 'FAIL'} ({len(errors)} errors, {len(warnings)} warnings)")
        return self.output

    def _check_schema(self, script: dict) -> list:
        errors = []
        for key in ["meta", "cast", "scenes", "rendering_notes"]:
            if key not in script:
                errors.append(f"Missing top-level key: '{key}'")
        meta = script.get("meta", {})
        for key in ["title", "chapter_id", "language", "target_duration_seconds"]:
            if key not in meta:
                errors.append(f"Missing meta key: '{key}'")
        if meta.get("language") != "en":
            errors.append(f"Language must be 'en', got '{meta.get('language')}'")
        dur = meta.get("target_duration_seconds", 0)
        if not (60 <= dur <= 600):
            errors.append(f"target_duration_seconds must be 60-600, got {dur}")
        return errors

    def _check_cast(self, script: dict) -> list:
        errors = []
        cast = script.get("cast", [])
        if not (2 <= len(cast) <= 5):
            errors.append(f"Cast must have 2-5 speakers, got {len(cast)}")
        has_narrator = False
        speaker_ids = set()
        for member in cast:
            sid = member.get("speaker_id", "")
            if sid in speaker_ids:
                errors.append(f"Duplicate speaker_id: '{sid}'")
            speaker_ids.add(sid)
            if member.get("type") == "narrator":
                has_narrator = True
            vp = member.get("voice_profile", {})
            if vp.get("age") and vp["age"] not in VALID_AGES:
                errors.append(f"Invalid age '{vp['age']}' for {sid}")
            if vp.get("gender_presentation") and vp["gender_presentation"] not in VALID_GENDERS:
                errors.append(f"Invalid gender '{vp['gender_presentation']}' for {sid}")
            if vp.get("pace") and vp["pace"] not in VALID_PACES:
                errors.append(f"Invalid pace '{vp['pace']}' for {sid}")
        if not has_narrator:
            errors.append("Cast must include at least one narrator")
        return errors

    def _check_scenes(self, script: dict) -> list:
        errors = []
        scenes = script.get("scenes", [])
        if not (1 <= len(scenes) <= 3):
            errors.append(f"Must have 1-3 scenes, got {len(scenes)}")
        cast_ids = {m["speaker_id"] for m in script.get("cast", [])}
        for scene in scenes:
            timeline = scene.get("timeline", [])
            if not (10 <= len(timeline) <= 40):
                errors.append(f"{scene.get('scene_id', '?')}: timeline must have 10-40 events, got {len(timeline)}")
            for event in timeline:
                etype = event.get("event_type", "")
                if etype not in VALID_EVENT_TYPES:
                    errors.append(f"Invalid event_type: '{etype}'")
                if etype == "line":
                    if event.get("speaker_id", "") not in cast_ids:
                        errors.append(f"Unknown speaker_id: '{event.get('speaker_id')}'")
                    if len(event.get("text", "")) > 220:
                        errors.append(f"Line text exceeds 220 chars: '{event['text'][:40]}...'")
                    if event.get("emotion", "") not in VALID_EMOTIONS:
                        errors.append(f"Invalid emotion: '{event.get('emotion')}'")
        return errors

    def _check_timeline_integrity(self, script: dict) -> list:
        errors = []
        for scene in script.get("scenes", []):
            timestamps = [e.get("t", 0) for e in scene.get("timeline", [])]
            for i in range(1, len(timestamps)):
                if timestamps[i] < timestamps[i - 1]:
                    errors.append(f"{scene['scene_id']}: timestamps not non-decreasing at index {i} ({timestamps[i-1]} -> {timestamps[i]})")
                    break
        return errors

    def _check_narrative_fidelity(self, script: dict, chapter_text: str) -> dict:
        """Use LLM to check if script faithfully represents the chapter."""
        script_summary = json.dumps(
            {s["scene_id"]: s["setting"] for s in script.get("scenes", [])},
            indent=2,
        )
        lines = []
        for scene in script.get("scenes", []):
            for e in scene.get("timeline", []):
                if e.get("event_type") == "line":
                    lines.append(f"[{e['speaker_id']}] ({e.get('emotion','')}) {e['text']}")

        prompt = f"""You are a QA reviewer for audiobook scripts.

Compare this audiobook script against the original chapter text.

ORIGINAL CHAPTER (first 1500 chars):
{chapter_text[:1500]}

SCRIPT SCENES: {script_summary}

SCRIPT LINES:
{chr(10).join(lines[:30])}

Check for:
1. Does the script capture the key plot points?
2. Are character names correct?
3. Are emotions appropriate for the scenes?
4. Any lines that contradict the original text?

Return JSON only:
{{"score": 1-10, "issues": ["issue1", "issue2"], "summary": "brief assessment"}}
"""
        try:
            result = self.call_llm_json(
                "You are a QA reviewer. Return ONLY valid JSON.",
                prompt,
                temperature=0.2,
            )
            self.log(f"Narrative fidelity score: {result.get('score', '?')}/10")
            return result
        except Exception as e:
            self.log(f"Narrative check failed: {e}")
            return {"score": 0, "issues": [], "summary": "Check failed"}

    # ── Casting evaluation ─────────────────────────────────────────

    def _evaluate_casting(self, input_data: dict) -> dict:
        casting = input_data["data"]
        errors = []

        voice_map = casting.get("voice_map", {})
        if not voice_map:
            errors.append("No voice_map provided")

        voice_ids = list(voice_map.values())
        if len(voice_ids) != len(set(voice_ids)):
            errors.append("Duplicate voice IDs found - voices must be distinct")

        if "spk_narrator" not in voice_map:
            errors.append("No narrator voice mapped")

        passed = len(errors) == 0
        self.output = {"passed": passed, "errors": errors, "warnings": [], "feedback": self._format_feedback(errors, [])}
        self.log(f"Casting QA: {'PASS' if passed else 'FAIL'}")
        return self.output

    # ── TTS evaluation ─────────────────────────────────────────────

    def _evaluate_tts(self, input_data: dict) -> dict:
        data = input_data["data"]
        errors = []

        generated_files = data.get("generated_files", [])
        if not generated_files:
            errors.append("No audio files generated")

        for f in generated_files:
            import os
            if not os.path.exists(f):
                errors.append(f"Audio file missing: {f}")
            else:
                size = os.path.getsize(f)
                if size < 1000:
                    errors.append(f"Audio file too small ({size} bytes): {f}")

        passed = len(errors) == 0
        self.output = {"passed": passed, "errors": errors, "warnings": [], "feedback": self._format_feedback(errors, [])}
        self.log(f"TTS QA: {'PASS' if passed else 'FAIL'}")
        return self.output

    # ── Final evaluation ───────────────────────────────────────────

    def _evaluate_final(self, input_data: dict) -> dict:
        data = input_data["data"]
        errors = []
        warnings = []

        # Check all required output files
        required_dirs = ["output/script", "output/audio", "output/prompts"]
        for d in required_dirs:
            import os
            if not os.path.isdir(d):
                errors.append(f"Missing output directory: {d}")

        required_files = [
            "output/manifest.json",
            "output/script/audio_script.json",
            "output/script/audio_script.md",
            "output/prompts/script_prompt.md",
            "output/prompts/casting_prompt.md",
        ]
        for fp in required_files:
            import os
            if not os.path.exists(fp):
                errors.append(f"Missing required file: {fp}")

        # Validate manifest
        import os
        if os.path.exists("output/manifest.json"):
            with open("output/manifest.json", "r") as f:
                manifest = json.load(f)
            for key in ["provider", "model", "cast_mapping", "generated_files", "known_limitations"]:
                if key not in manifest:
                    warnings.append(f"Manifest missing key: '{key}'")

        passed = len(errors) == 0
        self.output = {"passed": passed, "errors": errors, "warnings": warnings, "feedback": self._format_feedback(errors, warnings)}
        self.log(f"Final QA: {'PASS' if passed else 'FAIL'} ({len(errors)} errors, {len(warnings)} warnings)")
        return self.output

    # ── Helpers ─────────────────────────────────────────────────────

    def _format_feedback(self, errors: list, warnings: list) -> str:
        parts = []
        if errors:
            parts.append("ERRORS:\n" + "\n".join(f"  - {e}" for e in errors))
        if warnings:
            parts.append("WARNINGS:\n" + "\n".join(f"  - {w}" for w in warnings))
        return "\n".join(parts) if parts else "All checks passed."
