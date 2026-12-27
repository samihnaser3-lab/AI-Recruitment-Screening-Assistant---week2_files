# Mini ClassBuild

An AI course generator. It creates courses, lessons and quizzes, searches a PDF, writes lessons from it with citations, has a chatbot for each lesson, and saves, loads and exports courses.

Technologies: Python, Streamlit, Groq, Pydantic, pypdf, Sentence Transformers, NumPy, unittest.

## Installation

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

On Mac or Linux use `source venv/bin/activate`.

## API key

Copy `.env.example` to `.env` and put your Groq key in it. Never upload `.env`.

```
GROQ_API_KEY=your_api_key_here
```

## Run

```
python -m streamlit run app.py
```

## Tests

```
python scripts/run_evaluation.py
python scripts/final_check.py
```
