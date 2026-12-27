import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field

load_dotenv()
key = os.getenv("GROQ_API_KEY")
state = st.session_state

class LessonInfo(BaseModel):
    title: str
    objectives: list[str]
    summary: str

class Course(BaseModel):
    title: str
    description: str
    objectives: list[str]
    lessons: list[LessonInfo]

class Section(BaseModel):
    heading: str
    explanation: str
    example: str

class Exercise(BaseModel):
    question: str
    hint: str

class Lesson(BaseModel):
    introduction: str
    sections: list[Section] = Field(min_length=2, max_length=4)
    summary: str
    exercises: list[Exercise] = Field(min_length=2, max_length=2)

class Question(BaseModel):
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3)
    explanation: str

class Quiz(BaseModel):
    questions: list[Question] = Field(min_length=5, max_length=5)

def ask(prompt, model):
    prompt += f" Reply in JSON using this schema: {model.model_json_schema()}"
    response = Groq(api_key=key).chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    return model.model_validate_json(response.choices[0].message.content)

st.title("Mini ClassBuild")

if not key:
    st.error("GROQ_API_KEY is missing.")
    st.stop()

for k in list(state):
    if k.startswith("answer"):
        state[k] = state[k]

topic = st.text_input("Course topic")
level = st.selectbox("Level", ["Beginner", "Intermediate", "Advanced"])
count = st.slider("Number of lessons", 2, 5)

if st.button("Generate Course"):
    if not topic.strip():
        st.warning("Enter a topic.")
    else:
        try:
            course = ask(f"Create a {level} course about {topic} with exactly {count} lessons.", Course)
            if len(course.lessons) != count:
                st.error("Wrong number of lessons, try again.")
            else:
                for k in list(state):
                    if k.startswith(("answer", "done")):
                        del state[k]
                state.course, state.level, state.lessons, state.quizzes = course, level, {}, {}
        except Exception as e:
            st.error(f"Error: {e}")

if "course" not in state:
    st.stop()

course = state.course
st.header(course.title)
st.write(course.description)
for goal in course.objectives:
    st.write("-", goal)

for item in course.lessons:
    with st.expander(item.title):
        st.write(item.summary)
        for goal in item.objectives:
            st.write("-", goal)

titles = [item.title for item in course.lessons]
n = st.selectbox("Select a lesson", range(len(titles)), format_func=lambda i: titles[i])

if st.button("Generate Lesson") and n not in state.lessons:
    try:
        state.lessons[n] = ask(f"Write a {state.level} lesson: {course.lessons[n]}. Use 2 to 4 sections and exactly 2 exercises.", Lesson)
    except Exception as e:
        st.error(f"Error: {e}")

if n not in state.lessons:
    st.stop()

lesson = state.lessons[n]
st.write(lesson.introduction)
for s in lesson.sections:
    st.subheader(s.heading)
    st.write(s.explanation)
    st.info(s.example)
st.write(lesson.summary)
for e in lesson.exercises:
    st.write(e.question)
    with st.expander("Hint"):
        st.write(e.hint)

if st.button("Generate Quiz") and n not in state.quizzes:
    try:
        state.quizzes[n] = ask(f"Create exactly 5 questions with 4 options. correct is the option index 0-3. Lesson: {lesson}", Quiz)
    except Exception as e:
        st.error(f"Error: {e}")

if n not in state.quizzes:
    st.stop()

questions = state.quizzes[n].questions
answers = [
    st.radio(q.question, range(4), format_func=lambda i: q.options[i], index=None, key=f"answer{n}_{x}", disabled=f"done{n}" in state)
    for x, q in enumerate(questions)
]

if st.button("Submit Quiz"):
    if None in answers:
        st.warning("Answer all questions.")
    else:
        state[f"done{n}"] = True
        st.rerun()

if f"done{n}" in state:
    score = 0
    for q, a in zip(questions, answers):
        if a == q.correct:
            score += 1
            st.success(f"Correct: {q.options[q.correct]}")
        else:
            st.error(f"Wrong. Answer: {q.options[q.correct]}")
        st.write(q.explanation)
    st.subheader(f"Score: {score} / 5")

def retake():
    for x in range(5):
        state[f"answer{n}_{x}"] = None
    state.pop(f"done{n}", None)

st.button("Retake Quiz", on_click=retake)
