import io
import unittest
import numpy as np
from pypdf import PdfWriter
from rag import Chunk, read_pdf, search, split, valid_sources

def make_pdf(password=None):
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    if password:
        writer.encrypt(password)
    data = io.BytesIO()
    writer.write(data)
    return data.getvalue()

chunks = [Chunk(id=f"p{i}-c1", page=i, source="a.pdf", text="x") for i in (1, 2)]

class TestRag(unittest.TestCase):
    def test_split_overlaps(self):
        parts = split("abcdefghij", 6, 2)
        self.assertEqual(parts[0][-2:], parts[1][:2])

    def test_bad_pdfs(self):
        for data in [b"hello", make_pdf(), make_pdf("123"), b"0" * 11000000]:
            with self.assertRaises(ValueError):
                read_pdf(data, "a.pdf")

    def test_search_order(self):
        found = search(np.array([0, 1]), np.array([[1, 0], [0, 1]]), chunks)
        self.assertEqual(found[0][0].page, 2)

    def test_citations(self):
        found = [(chunks[0], 0.9)]
        self.assertEqual(valid_sources(["p1-c1", "p9-c9"], found), ["a.pdf, page 1 (p1-c1)"])

unittest.main()
