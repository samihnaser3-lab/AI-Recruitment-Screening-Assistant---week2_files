import sys
sys.path.insert(0, ".")
from fake import *

def generate(*replies):
    with mock_groq(*replies):
        app = new_app()
        make_course(app)
    return "course" in app.session_state

def grounded(source):
    with mock_groq(COURSE, {**LESSON, "enough_info": True, "sources": [source]}):
        app = new_app()
        make_course(app)
        chunk = types.SimpleNamespace(id="p1-c1", page=1, source="a.pdf", text="t")
        app.session_state.doc = {"pages": 1, "chunks": [chunk], "vectors": np.ones((1, 2))}
        app.run()
        app.checkbox[0].check().run()
        click(app, "Generate Lesson")
    return 0 in app.session_state.lessons

def lesson(*replies):
    with mock_groq(COURSE, *replies):
        app = new_app()
        make_course(app)
        click(app, "Generate Lesson")
    return 0 in app.session_state.lessons

def quiz(*replies):
    with mock_groq(COURSE, LESSON, *replies):
        app = new_app()
        make_course(app)
        click(app, "Generate Lesson")
        click(app, "Generate Quiz")
    return 0 in app.session_state.quizzes

scenarios = {
    "Valid lesson": (lesson(LESSON), True),
    "Lesson missing fields": (lesson({}, {}, {}), False),
    "Lesson with one exercise": (lesson(*[{**LESSON, "exercises": [exercise]}] * 3), False),
    "Valid quiz": (quiz(QUIZ), True),
    "Quiz invalid JSON": (quiz("{", "{", "{"), False),
    "Quiz with 4 questions": (quiz(*[{"questions": [question] * 4}] * 3), False),
    "Valid course": (generate(COURSE), True),
    "Invalid JSON": (generate("{", "{", "{"), False),
    "Missing fields": (generate({}, {}, {}), False),
    "Wrong format": (generate(*[{**COURSE, "lessons": "x"}] * 3), False),
    "Retry then success": (generate("{", COURSE), True),
    "Valid citation": (grounded("p1-c1"), True),
    "Fake citation": (grounded("p9-c9"), False),
}
failed = 0
for name, (result, expected) in scenarios.items():
    failed += result != expected
    print("PASS" if result == expected else "FAIL", name)
print(f"{len(scenarios) - failed}/{len(scenarios)} passed")
sys.exit(failed > 0)
