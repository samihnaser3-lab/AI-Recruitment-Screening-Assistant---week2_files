# Mini ClassBuild

AI course generator using Python, Streamlit and Groq.

## Installation

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

On Mac or Linux use `source venv/bin/activate`.

Create a file named `.env`:

```
GROQ_API_KEY=your_api_key_here
```

## Run

```
streamlit run app.py
```

## PDF features

Upload a PDF to search it and generate lessons from it. The embedding model is downloaded on first use.

## Tests

```
python test_rag.py
```
