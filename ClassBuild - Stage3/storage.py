import json
import uuid
from pathlib import Path

FOLDER = Path("saved_courses")

def save(data):
    FOLDER.mkdir(exist_ok=True)
    name = uuid.uuid4().hex[:8]
    (FOLDER / f"{name}.json").write_text(json.dumps({"version": 1, **data}), encoding="utf-8")
    return name

def saved():
    titles = {}
    for path in FOLDER.glob("*.json"):
        try:
            titles[path.stem] = load(path.stem)["course"]["title"]
        except Exception:
            titles[path.stem] = "Damaged file"
    return titles

def load(name):
    data = json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))
    if data.get("version") != 1:
        raise ValueError("Incompatible file.")
    return data

def to_markdown(data):
    course = data["course"]
    text = [f"# {course['title']}", course["description"]]
    text += [f"- {o}" for o in course["objectives"]]
    for item in course["lessons"]:
        text += [f"## {item['title']}", item["summary"]]
    for n, lesson in data["lessons"].items():
        text += [f"## Lesson {int(n) + 1}", lesson["introduction"]]
        for s in lesson["sections"]:
            text += [f"### {s['heading']}", s["explanation"], s["example"]]
        text += [lesson["summary"], "### Exercises"]
        text += [f"- {e['question']} (Hint: {e['hint']})" for e in lesson["exercises"]]
        text += data["sources"].get(n, [])
    key = ["# Answer Key"]
    for n, quiz in data["quizzes"].items():
        text.append(f"## Quiz {int(n) + 1}")
        key.append(f"## Quiz {int(n) + 1}")
        for i, q in enumerate(quiz["questions"], 1):
            text.append(f"{i}. {q['question']}")
            text += [f"- {o}" for o in q["options"]]
            key.append(f"{i}. {q['options'][q['correct']]} - {q['explanation']}")
    return "\n\n".join(text + key)
