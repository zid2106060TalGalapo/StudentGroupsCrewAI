import json
from collections import defaultdict


def _load_students(students):
    if isinstance(students, str):
        students = json.loads(students)
    return students


def _load_projects(projects):
    if isinstance(projects, str):
        projects = json.loads(projects)
    if isinstance(projects, dict) and "projects" in projects:
        return projects["projects"]
    return projects


def _load_weights(weights):
    if isinstance(weights, str):
        weights = json.loads(weights)
    return weights


def _preference_list(student):
    return [
        student.get("PreferredProject1"),
        student.get("PreferredProject2"),
        student.get("PreferredProject3"),
    ]


def run_allocator(students, projects, weights):
    students = _load_students(students)
    projects = _load_projects(projects)
    weights = _load_weights(weights)

    project_meta = {project["project_name"]: project for project in projects}
    project_names = [project["project_name"] for project in projects]
    allocation = {name: [] for name in project_names}

    preference_weight = weights.get("preference_weight", 5)
    size_weight = weights.get("size_weight", 2)

    def fill_ratio(project_name):
        max_size = project_meta[project_name]["max_team_size"]
        return len(allocation[project_name]) / max_size

    def has_capacity(project_name):
        return len(allocation[project_name]) < project_meta[project_name]["max_team_size"]

    ordered_students = sorted(
        students,
        key=lambda student: (
            student["StudentID"],
            student.get("Major", ""),
            student.get("Name", ""),
        ),
    )

    for student in ordered_students:
        best_project = None
        best_score = None
        preferences = _preference_list(student)

        for project_name in project_names:
            if not has_capacity(project_name):
                continue

            if project_name in preferences:
                preference_rank = preferences.index(project_name) + 1
                preference_score = preference_weight * (4 - preference_rank)
            else:
                preference_score = 0

            balance_score = size_weight * (1 - fill_ratio(project_name))
            score = preference_score + balance_score
            tie_breaker = (
                -score,
                fill_ratio(project_name),
                project_name,
            )

            if best_score is None or tie_breaker < best_score:
                best_score = tie_breaker
                best_project = project_name

        if best_project is None:
            raise ValueError("No project capacity left for student allocation.")

        allocation[best_project].append(student["StudentID"])

    underfilled = []
    for project_name, student_ids in allocation.items():
        min_size = project_meta[project_name]["min_team_size"]
        if 0 < len(student_ids) < min_size:
            underfilled.append(project_name)

    if underfilled:
        donors = sorted(
            [
                project_name
                for project_name, student_ids in allocation.items()
                if len(student_ids) > project_meta[project_name]["min_team_size"]
            ],
            key=lambda name: (-len(allocation[name]), name),
        )

        for project_name in underfilled:
            min_size = project_meta[project_name]["min_team_size"]
            while len(allocation[project_name]) < min_size and donors:
                donor_name = donors[0]
                if len(allocation[donor_name]) <= project_meta[donor_name]["min_team_size"]:
                    donors.pop(0)
                    continue

                moved_student = allocation[donor_name].pop()
                allocation[project_name].append(moved_student)
                donors = sorted(
                    donors,
                    key=lambda name: (-len(allocation[name]), name),
                )

    return {
        project_name: student_ids
        for project_name, student_ids in allocation.items()
        if student_ids
    }


def summarize_allocation(students, allocation):
    if isinstance(students, str):
        students = json.loads(students)

    student_lookup = {student["StudentID"]: student for student in students}
    preference_hits = defaultdict(int)

    for project_name, student_ids in allocation.items():
        for student_id in student_ids:
            preferences = _preference_list(student_lookup[student_id])
            if project_name in preferences:
                preference_hits[preferences.index(project_name) + 1] += 1
            else:
                preference_hits[0] += 1

    return {
        "first_choice": preference_hits[1],
        "second_choice": preference_hits[2],
        "third_choice": preference_hits[3],
        "unranked": preference_hits[0],
    }
