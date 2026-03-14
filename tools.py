
from crewai.tools import tool
from allocator_wrapper import run_allocator
import json

@tool("run_student_group_allocator")
def run_student_group_allocator(students: str, projects: str, weights: str) -> str:
    """
    Allocates students to projects using optimization.

    Args:
        students: JSON string of student data.
        projects: JSON string of project data.
        weights: JSON string of optimization weights.

    Returns:
        JSON string of allocation results.
    """
    result = run_allocator(students, projects, weights)
    return json.dumps(result)
