# Script Generation Prompt

**Title:** The Copper Key

## System Prompt
You are a JSON generator. Output ONLY valid JSON. No markdown, no explanation.

## Approach
- The ScriptWriterAgent sends the chapter text to GPT-4o-mini
- It requests structured JSON following the audiobook schema
- The QAEvaluatorAgent validates the output (schema + narrative fidelity)
- If QA fails, the script is regenerated with feedback (up to 2 retries)

## Input Chapter (first 500 chars)
```
Title: The Copper Key 
Chapter 3: Rain on Platform Nine 
The rain started as a polite tapping, then turned into a steady drumming that made the 
streetlights blur. Mira pulled her hood tighter and checked the time on the cracked screen of her 
phone. 11:47 p.m. Platform Nine would be empty at this hour—empty enough, she told herself, 
for a quick mistake and a quick exit. 
Across the station forecourt, an old clock ticked with the confidence of something that had never 
met a deadline. Beneath i
```
