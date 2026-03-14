# Student Grouping CrewAI Demo

This project is a simple **agentic AI demo** for student project group allocation.

The workflow is intentionally easy to explain:

1. `Goal Interpreter` converts the teacher request into deterministic weights.
2. `Data Loader` reads `students.csv` and `projects.json`.
3. `Allocation Agent` runs a deterministic allocator based on preferences and team capacity.
4. `Critic Agent` evaluates preference satisfaction and team-size quality.
5. `Reporting Agent` writes a short teacher-facing report.

## Why this version is demo-friendly

- It always produces output files.
- It does not depend on a live Ollama server or external API to complete the demo.
- It keeps the CrewAI-style agent/task structure in YAML so the project still looks like a real agentic workflow.
- The allocator is deterministic, so repeated runs give the same result.

## Run

Use the project virtual environment:

```powershell
.\.venv\Scripts\python.exe run_crew.py
```

Optional:

```powershell
$env:TEACHER_GOAL="Create a simple fair allocation demo with strong preference matching"
.\.venv\Scripts\python.exe run_crew.py
```

## Outputs

The script writes:

- `output/allocation.csv`
- `output/group_emails.json`
- `output/teacher_report.md`

## Notes

- `tools.py` still exposes the allocator as a CrewAI tool.
- If you later want a live LLM-backed CrewAI version, you can keep the same YAML structure and swap the simulated orchestration for real `Agent`, `Task`, and `Crew` execution.
