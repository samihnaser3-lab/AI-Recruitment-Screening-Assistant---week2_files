import json
import os
import sys
import tempfile
import types
from pathlib import Path
from unittest.mock import MagicMock, patch
import numpy as np
from streamlit.testing.v1 import AppTest
import storage

class Embedder:
    calls = 0

    def __init__(self, name):
        pass

    def encode(self, text):
        if isinstance(text, list):
            Embedder.calls += 1
            return np.ones((len(text), 2))
        return np.ones(2)

sys.modules["sentence_transformers"] = types.SimpleNamespace(SentenceTransformer=Embedder)
os.environ["GROQ_API_KEY"] = "test"
storage.FOLDER = Path(tempfile.mkdtemp())

info = {"title": "L", "objectives": ["a"], "summary": "s"}
COURSE = {"title": "C", "description": "d", "objectives": ["a"], "lessons": [info, {**info, "title": "M"}]}
section = {"heading": "h", "explanation": "e", "example": "x"}
exercise = {"question": "q", "hint": "h"}
LESSON = {"introduction": "intro", "sections": [section] * 2, "summary": "s", "exercises": [exercise] * 2}
question = {"question": "q", "options": ["a", "b", "c", "d"], "correct": 0, "explanation": "e"}
QUIZ = {"questions": [question] * 5}

def reply(data):
    message = MagicMock()
    message.choices[0].message.content = data if isinstance(data, str) else json.dumps(data)
    return message

def mock_groq(*replies):
    client = MagicMock()
    client.return_value.chat.completions.create.side_effect = [reply(r) for r in replies]
    return patch("groq.Groq", client)

def new_app():
    return AppTest.from_file("app.py", default_timeout=30).run()

def click(app, label):
    next(b for b in app.button if b.label == label).click().run()

def make_course(app):
    next(t for t in app.text_input if t.label == "Course topic").input("Python")
    app.slider[0].set_value(2)
    click(app, "Generate Course")
