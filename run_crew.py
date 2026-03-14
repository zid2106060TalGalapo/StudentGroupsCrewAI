import csv
import json
import os
from pathlib import Path

import yaml

from allocator_wrapper import run_allocator, summarize_allocation
from tools import run_student_group_allocator


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

DEFAULT_TEACHER_GOAL = (
    "Create balanced project groups that respect student preferences where possible, "
    "avoid overfilling teams, and keep the process transparent for a classroom demo."
)


def load_yaml(filename):
    with open(BASE_DIR / filename, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_students():
    with open(DATA_DIR / "students.csv", "r", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_projects():
    with open(DATA_DIR / "projects.json", "r", encoding="utf-8") as handle:
        return json.load(handle)["projects"]


def interpret_goal(goal_text):
    lowered = goal_text.lower()
    weights = {
        "preference_weight": 5,
        "fairness_weight": 3,
        "size_weight": 2,
        "search_iterations": 1,
    }

    if "balanced" in lowered or "fair" in lowered:
        weights["fairness_weight"] = 4
        weights["size_weight"] = 3
    if "preference" in lowered:
        weights["preference_weight"] = 6
    if "simple" in lowered or "demo" in lowered or "deterministic" in lowered:
        weights["search_iterations"] = 1

    return {
        "teacher_goal": goal_text,
        "weights": weights,
        "reasoning": (
            "The goal emphasizes a simple, balanced, and preference-aware allocation, "
            "so the simulation prioritizes first choices while keeping team sizes stable."
        ),
    }


def evaluate_allocation(students, projects, allocation):
    summary = summarize_allocation(students, allocation)
    project_lookup = {project["project_name"]: project for project in projects}
    team_sizes = {
        project_name: len(student_ids)
        for project_name, student_ids in sorted(allocation.items())
    }

    size_issues = []
    for project_name, size in team_sizes.items():
        project = project_lookup[project_name]
        if size < project["min_team_size"] or size > project["max_team_size"]:
            size_issues.append(
                f"{project_name}: size {size}, expected {project['min_team_size']}-{project['max_team_size']}"
            )

    return {
        "team_sizes": team_sizes,
        "preference_summary": summary,
        "size_issues": size_issues,
        "quality_statement": (
            "Allocation completed deterministically with stable team sizes and preference coverage."
            if not size_issues
            else "Allocation completed, but some teams fall outside their recommended size range."
        ),
    }


def generate_report(crew_config, interpreted_goal, evaluation, allocation):
    lines = [
        f"# {crew_config['name']} Demo Report",
        "",
        "## Teacher Goal",
        interpreted_goal["teacher_goal"],
        "",
        "## Workflow Summary",
        interpreted_goal["reasoning"],
        "",
        "## Preference Satisfaction",
        f"- First choice: {evaluation['preference_summary']['first_choice']}",
        f"- Second choice: {evaluation['preference_summary']['second_choice']}",
        f"- Third choice: {evaluation['preference_summary']['third_choice']}",
        f"- Unranked assignment: {evaluation['preference_summary']['unranked']}",
        "",
        "## Team Sizes",
    ]

    for project_name, size in evaluation["team_sizes"].items():
        lines.append(f"- {project_name}: {size} students")

    lines.extend(
        [
            "",
            "## Allocation Quality",
            evaluation["quality_statement"],
        ]
    )

    if evaluation["size_issues"]:
        lines.append("")
        lines.append("## Size Issues")
        for issue in evaluation["size_issues"]:
            lines.append(f"- {issue}")

    lines.extend(["", "## Final Allocation"])
    for project_name, student_ids in sorted(allocation.items()):
        lines.append(f"- {project_name}: {', '.join(student_ids)}")

    return "\n".join(lines) + "\n"


def save_outputs(students, allocation, report_text):
    OUTPUT_DIR.mkdir(exist_ok=True)

    student_emails = {student["StudentID"]: student["Email"] for student in students}

    with open(OUTPUT_DIR / "allocation.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["StudentID", "Project"])
        for project_name, student_ids in sorted(allocation.items()):
            for student_id in student_ids:
                writer.writerow([student_id, project_name])

    group_emails = {
        project_name: [student_emails[student_id] for student_id in student_ids]
        for project_name, student_ids in sorted(allocation.items())
    }
    with open(OUTPUT_DIR / "group_emails.json", "w", encoding="utf-8") as handle:
        json.dump(group_emails, handle, indent=2)

    with open(OUTPUT_DIR / "teacher_report.md", "w", encoding="utf-8") as handle:
        handle.write(report_text)


def simulate_agentic_workflow(goal_text):
    crew_config = load_yaml("crew.yaml")
    agents_config = load_yaml("agents.yaml")
    tasks_config = load_yaml("tasks.yaml")
    students = load_students()
    projects = load_projects()

    interpreted_goal = interpret_goal(goal_text)
    allocation_json = run_student_group_allocator.run(
        students=json.dumps(students),
        projects=json.dumps({"projects": projects}),
        weights=json.dumps(interpreted_goal["weights"]),
    )
    allocation = json.loads(allocation_json)
    evaluation = evaluate_allocation(students, projects, allocation)
    report = generate_report(crew_config, interpreted_goal, evaluation, allocation)

    save_outputs(students, allocation, report)

    return {
        "crew": crew_config["name"],
        "agents": list(agents_config.keys()),
        "tasks": list(tasks_config.keys()),
        "goal": interpreted_goal,
        "allocation": allocation,
        "evaluation": evaluation,
        "report": report,
    }


def print_summary(result):
    print(f"Crew demo: {result['crew']}")
    print(f"Teacher goal: {result['goal']['teacher_goal']}")
    print("Preference satisfaction:")
    print(f"  First choice: {result['evaluation']['preference_summary']['first_choice']}")
    print(f"  Second choice: {result['evaluation']['preference_summary']['second_choice']}")
    print(f"  Third choice: {result['evaluation']['preference_summary']['third_choice']}")
    print(f"  Unranked: {result['evaluation']['preference_summary']['unranked']}")
    print("Output files:")
    print(f"  {OUTPUT_DIR / 'allocation.csv'}")
    print(f"  {OUTPUT_DIR / 'group_emails.json'}")
    print(f"  {OUTPUT_DIR / 'teacher_report.md'}")


def main():
    goal_text = os.getenv("TEACHER_GOAL", DEFAULT_TEACHER_GOAL)
    result = simulate_agentic_workflow(goal_text)
    print_summary(result)


if __name__ == "__main__":
    main()
