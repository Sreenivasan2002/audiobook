"""
Multi-Agent Audiobook Pipeline
===============================
Runs the full audiobook generation pipeline using specialized AI agents:

  1. ScriptWriterAgent   - Converts chapter text to structured JSON script
  2. QAEvaluatorAgent    - Validates output of each stage (retry on failure)
  3. CastingDirectorAgent - Assigns TTS voices to characters
  4. TTSProducerAgent    - Generates speech audio via OpenAI TTS
  5. SFXMixEngineerAgent - Creates SFX/BGM and mixes with voice audio
  6. OrchestratorAgent   - Coordinates all agents in sequence

Usage:
    python run_pipeline.py                  # Full pipeline
    python run_pipeline.py --dry-run        # Script generation only (no audio)
"""

import sys
from agents.orchestrator import OrchestratorAgent


def main():
    dry_run = "--dry-run" in sys.argv

    # Read chapter
    with open("chapter.txt", "r", encoding="utf-8") as f:
        chapter_text = f.read().strip()

    print(f"Chapter loaded: {len(chapter_text)} characters")

    orchestrator = OrchestratorAgent()
    result = orchestrator.run({
        "chapter_text": chapter_text,
        "title": "The Copper Key",
        "chapter_id": "chapter_03",
        "target_duration": 180,
        "dry_run": dry_run,
    })

    print(f"\nPipeline status: {result['status']}")

    if result["status"] == "complete":
        final_qa = result["results"].get("final_qa", {})
        if final_qa.get("passed"):
            print("All QA checks passed!")
        else:
            print(f"Some QA issues: {final_qa.get('feedback', '')}")


if __name__ == "__main__":
    main()
