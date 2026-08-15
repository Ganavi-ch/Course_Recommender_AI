"""Prerequisite-aware course recommendation agent.

Run: python app.py --profile data/profiles.json --student beginner_analyst
"""

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).parent
# Load GEMINI_API_KEY from a local .env file when present. Environment variables
# set in the terminal still take precedence.


def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def load_environment_file(path=ROOT / ".env"):
    """Load environment variables from a local .env file if present."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = [part.strip() for part in line.split("=", 1)]
        if key and not os.getenv(key):
            os.environ[key] = value.strip('"\'')


load_environment_file()


def normalise(values):
    return {value.strip().lower() for value in values}


def eligible_courses(catalogue, known_skills, goal):
    """Return the shortest prerequisite-valid path to the best goal-aligned course."""
    remaining = {course["id"]: course for course in catalogue}
    acquired = set(known_skills)
    path = []
    goal_text = goal.lower()

    def goal_score(course):
        # Longer matching phrases are more specific: "data analysis" beats "data".
        return sum(len(keyword) for keyword in course["goal_keywords"] if keyword in goal_text)

    target = max(catalogue, key=goal_score)
    selected = set()

    def add_with_prerequisites(course):
        """Select a target and, recursively, a teacher for each missing prerequisite."""
        if course["id"] in selected:
            return
        selected.add(course["id"])
        for prerequisite in normalise(course["prerequisites"]) - acquired:
            teachers = [item for item in catalogue if prerequisite in normalise(item["skills_taught"])]
            if not teachers:
                raise ValueError(f"Catalogue has no course that teaches prerequisite: {prerequisite}")
            add_with_prerequisites(min(teachers, key=lambda item: len(item["prerequisites"])))

    add_with_prerequisites(target)

    while remaining:
        available = [
            course for course in remaining.values()
            if course["id"] in selected
            if not normalise(course["skills_taught"]).issubset(acquired)
            if normalise(course["prerequisites"]).issubset(acquired)
        ]
        if not available:
            break

        def score(course):
            relevance = 1 if course["id"] == target["id"] else 0
            level_bonus = {"Beginner": 3, "Intermediate": 2, "Advanced": 1}[course["level"]]
            return relevance * 10 + level_bonus

        chosen = max(available, key=score)
        path.append(chosen)
        acquired.update(normalise(chosen["skills_taught"]))
        remaining.pop(chosen["id"])

        # Stop once every selected course has been completed.
        if all(course_id not in remaining for course_id in selected):
            break

    return path


def deterministic_reasons(profile, path):
    reasons = []
    current_skills = normalise(profile["known_skills"])
    for index, course in enumerate(path, start=1):
        prerequisites = normalise(course["prerequisites"])
        new_skills = normalise(course["skills_taught"]) - current_skills
        reason = (
            f"Step {index}: You already meet its prerequisites ({', '.join(course['prerequisites']) or 'none'}). "
            f"It adds {', '.join(sorted(new_skills))}, which supports your goal of {profile['goal']}."
        )
        reasons.append({"course_id": course["id"], "reason": reason})
        current_skills.update(normalise(course["skills_taught"]))
    return reasons


def gemini_reasons(profile, path):
    """Ask Gemini for concise personalized explanations; selection remains deterministic."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to enable Gemini explanations.") from exc

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set.")

    compact_path = [
        {key: course[key] for key in ("id", "title", "level", "prerequisites", "skills_taught", "description")}
        for course in path
    ]
    prompt = f"""You are a learning-path advisor. The course order below was already validated by Python.
Do not add, remove, reorder, or invent courses. Give one encouraging, specific reason for each course.
Return ONLY valid JSON: {{\"recommendations\": [{{\"course_id\": \"...\", \"reason\": \"...\"}}]}}.

Student profile: {json.dumps(profile)}
Validated course order: {json.dumps(compact_path)}"""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            # We do not use tools, so disable automatic function calling explicitly.
            config=types.GenerateContentConfig(
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)
            ),
        )
    except Exception as exc:
        raise RuntimeError(f"Gemini request failed: {exc}") from exc

    text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    result = json.loads(text)
    if len(result.get("recommendations", [])) != len(path):
        raise RuntimeError("Gemini returned an incomplete recommendation list.")
    return result["recommendations"]


def recommend(profile, catalogue, use_gemini=True):
    path = eligible_courses(catalogue, normalise(profile["known_skills"]), profile["goal"])
    if not path:
        raise ValueError("No course path could be formed from the supplied catalogue.")
    source = "deterministic fallback"
    reasons = deterministic_reasons(profile, path)
    if use_gemini:
        try:
            reasons = gemini_reasons(profile, path)
            source = "Gemini"
        except Exception as error:
            print(f"Note: {error} Using deterministic explanations instead.")

    course_reasons = {item["course_id"]: item["reason"] for item in reasons}
    return {
        "student": profile["name"],
        "goal": profile["goal"],
        "known_skills": profile["known_skills"],
        "explanation_source": source,
        "learning_path": [
            {"order": index, "course_id": course["id"], "course": course["title"], "level": course["level"],
             "duration_weeks": course["duration_weeks"], "reason": course_reasons[course["id"]]}
            for index, course in enumerate(path, start=1)
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Generate a personalized course learning path.")
    parser.add_argument("--catalogue", default=str(ROOT / "data" / "catalogue.json"))
    parser.add_argument("--profile", default=str(ROOT / "data" / "profiles.json"))
    parser.add_argument("--student", required=True, help="Student ID from the profiles file")
    parser.add_argument("--no-gemini", action="store_true", help="Use local explanations only")
    parser.add_argument("--output", help="Optional JSON output file")
    args = parser.parse_args()

    load_environment_file()

    profiles = load_json(args.profile)
    profile = next((item for item in profiles if item["id"] == args.student), None)
    if profile is None:
        valid = ", ".join(item["id"] for item in profiles)
        parser.error(f"Unknown student. Choose one of: {valid}")
    result = recommend(profile, load_json(args.catalogue), not args.no_gemini)
    rendered = json.dumps(result, indent=2)
    print(rendered)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
