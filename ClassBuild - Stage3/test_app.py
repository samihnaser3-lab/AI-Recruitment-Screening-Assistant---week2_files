import unittest
from unittest.mock import patch
from fake import *
from rag import read_pdf

class Upload:
    def __init__(self, data):
        self.name = "a.pdf"
        self.data = data

    def getvalue(self):
        return self.data

def text_pdf(word):
    stream = f"BT /F1 12 Tf 10 100 Td ({word}) Tj ET"
    return f"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length {len(stream)}>>stream
{stream}
endstream endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
trailer<</Root 1 0 R>>
startxref
0
%%EOF""".encode()

class TestApp(unittest.TestCase):
    def test_workflow_chat_save_load(self):
        answer = {"answer": "yes", "supported": True, "sources": []}
        with mock_groq(COURSE, LESSON, answer, QUIZ):
            app = new_app()
            make_course(app)
            click(app, "Generate Lesson")
            app.chat_input[0].set_value("why?").run()
            self.assertEqual(len(app.chat_message), 2)
            click(app, "Generate Quiz")
            for radio in app.radio:
                radio.set_value(0)
            click(app, "Submit Quiz")
            self.assertEqual(app.subheader[-1].value, "Score: 5 / 5")
            app.selectbox[-1].set_value(1).run()
            self.assertEqual(len(app.chat_message), 0)
            click(app, "Save Course")
        other = new_app()
        click(other, "Load Course")
        self.assertEqual(other.session_state.course.title, "C")
        data = storage.load(list(storage.saved())[0])
        self.assertIn("# Answer Key", storage.to_markdown(data))

    def test_damaged_file(self):
        storage.FOLDER.mkdir(exist_ok=True)
        (storage.FOLDER / "bad.json").write_text("{")
        self.assertEqual(storage.saved()["bad"], "Damaged file")
        (storage.FOLDER / "bad.json").unlink()

    def test_pdf_lesson_and_replace(self):
        self.assertIn("Hello", read_pdf(text_pdf("Hello"), "a.pdf")[1][0].text)
        grounded = {**LESSON, "enough_info": True, "sources": ["p1-c1"]}
        Embedder.calls = 0
        with mock_groq(COURSE, grounded), patch("streamlit.file_uploader") as upload:
            upload.return_value = Upload(text_pdf("Hello"))
            app = new_app()
            make_course(app)
            app.checkbox[0].check().run()
            click(app, "Generate Lesson")
            self.assertIn("page 1", app.session_state.sources[0][0])
            app.run()
            self.assertEqual(Embedder.calls, 1)
            upload.return_value = Upload(text_pdf("Bye"))
            app.run()
            self.assertNotIn(0, app.session_state.lessons)

if __name__ == "__main__":
    unittest.main()
