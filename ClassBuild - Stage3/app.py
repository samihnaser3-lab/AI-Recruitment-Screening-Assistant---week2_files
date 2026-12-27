import hashlib
import os
import streamlit as st
import storage
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from rag import read_pdf, search, valid_sources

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

class PdfLesson(Lesson):
    enough_info: bool
    sources: list[str]

class Answer(BaseModel):
    answer: str
    supported: bool
    sources: list[str]

@st.cache_resource
def embedder():
    return SentenceTransformer("all-MiniLM-L6-v2")

def find(text, k):
    doc = state.doc
    return search(embedder().encode(text), doc["vectors"], doc["chunks"], k)

def drop(n):
    for d in (state.lessons, state.quizzes, state.sources):
        d.pop(n, None)
    for k in [f"done{n}"] + [f"answer{n}_{x}" for x in range(5)]:
        state.pop(k, None)

def ask(prompt, model):
    prompt += f" Reply in JSON using this schema: {model.model_json_schema()}"
    for attempt in range(3):
        response = Groq(api_key=key).chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        try:
            return model.model_validate_json(response.choices[0].message.content)
        except ValueError:
            if attempt == 2:
                raise

st.title("Mini ClassBuild")

if not key:
    st.error("GROQ_API_KEY is missing.")
    st.stop()

for k in list(state):
    if k.startswith("answer"):
        state[k] = state[k]

state.setdefault("sources", {})
file = st.file_uploader("Upload PDF", type="pdf")
file_id = hashlib.md5(file.getvalue()).hexdigest() if file else None

if file_id != state.get("file_id"):
    for n in list(state.sources):
        drop(n)
    state.pop("doc", None)
    state.pop("file_id", None)
    if file:
        try:
            pages, chunks = read_pdf(file.getvalue(), file.name)
            vectors = embedder().encode([c.text for c in chunks])
            state.doc = {"pages": pages, "chunks": chunks, "vectors": vectors}
            state.file_id = file_id
        except Exception as e:
            st.error(str(e))

if "doc" in state:
    st.write(f"Pages: {state.doc['pages']}, Chunks: {len(state.doc['chunks'])}")
    query = st.text_input("Search in PDF")
    if query:
        for c, score in find(query, 3):
            st.write(f"Page {c.page}, score {score:.2f}")
            st.caption(c.text)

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
                state.sources = {}
                state.course, state.level, state.lessons, state.quizzes = course, level, {}, {}
        except Exception as e:
            st.error(f"Error: {e}")

def course_data():
    return {
        "level": state.level,
        "course": state.course.model_dump(),
        "lessons": {str(n): x.model_dump() for n, x in state.lessons.items()},
        "quizzes": {str(n): x.model_dump() for n, x in state.quizzes.items()},
        "sources": {str(n): x for n, x in state.sources.items()},
    }

with st.sidebar:
    if "course" in state:
        if st.button("Save Course"):
            st.success(f"Saved: {storage.save(course_data())}")
        if st.button("Export to Markdown"):
            st.download_button("Download", storage.to_markdown(course_data()), "course.md")
    titles = storage.saved()
    if titles:
        name = st.selectbox("Saved courses", list(titles), format_func=lambda x: f"{titles[x]} ({x})")
        if st.button("Load Course"):
            try:
                data = storage.load(name)
                course = Course.model_validate(data["course"])
                lessons = {int(n): Lesson.model_validate(x) for n, x in data["lessons"].items()}
                quizzes = {int(n): Quiz.model_validate(x) for n, x in data["quizzes"].items()}
                sources = {int(n): x for n, x in data["sources"].items()}
                for k in list(state):
                    if k.startswith(("answer", "done")):
                        del state[k]
                state.course, state.level = course, data["level"]
                state.lessons, state.quizzes, state.sources = lessons, quizzes, sources
            except Exception:
                st.error("Could not load this file.")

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

use_pdf = "doc" in state and st.checkbox("Use the PDF")


if st.button("Generate Lesson") and (n not in state.lessons or use_pdf != (n in state.sources)):
    try:
        prompt = f"Write a {state.level} lesson: {course.lessons[n]}. Use 2 to 4 sections and exactly 2 exercises."
        model, found = Lesson, []
        if use_pdf:
            model, found = PdfLesson, find(f"{course.lessons[n].title} {course.lessons[n].summary}", 5)
            text = " ".join(f"[{c.id}] {c.text}" for c, _ in found)
            prompt += f" Use only this text, put used chunk ids in sources, set enough_info to false if it is not enough: {text}"
        result = ask(prompt, model)
        sources = valid_sources(result.sources, found) if use_pdf else []
        if use_pdf and (found[0][1] < 0.25 or not result.enough_info or not sources):
            st.warning("Not enough information in the PDF. Untick 'Use the PDF'.")
        else:
            drop(n)
            state.lessons[n] = result
            if use_pdf:
                state.sources[n] = sources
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

for source in state.sources.get(n, []):
    st.caption(source)

st.subheader("Chat")
pdf_chat = "doc" in state and st.checkbox("Answer from the PDF")
chats = state.setdefault("chats", {})
chat_id = (state.get("file_id"), lesson.introduction)
history = chats.get(chat_id, [])
for m in history:
    st.chat_message(m["role"]).write(m["text"])

with st.container():
    question = st.chat_input("Ask about this lesson")

if question:
    try:
        prompt = f"Answer about this lesson, set supported to false if you cannot. Lesson: {lesson}. History: {history[-6:]}. Question: {question}"
        found = []
        if pdf_chat:
            found = find(" ".join([m["text"] for m in history[-2:-1]] + [question]), 3)
            text = " ".join(f"[{c.id}] {c.text}" for c, _ in found)
            prompt += f" Use only this PDF text and put used chunk ids in sources: {text}"
        reply = ask(prompt, Answer)
        text = reply.answer
        sources = valid_sources(reply.sources, found)
        if not reply.supported or (pdf_chat and not sources):
            text = "I don't have enough information to answer that."
        elif sources:
            text += " Sources: " + ", ".join(sources)
        chats[chat_id] = history + [{"role": "user", "text": question}, {"role": "assistant", "text": text}]
        st.rerun()
    except Exception as e:
        st.error(f"Error: {e}")

if st.button("Clear Chat"):
    chats.pop(chat_id, None)
    st.rerun()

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
