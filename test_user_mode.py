import unittest

from openpyxl import load_workbook

from app import app
from followup import Meeting, render_file
from user_mode import participants, progress, track_progress


class UserModeTests(unittest.TestCase):
    def test_speakers(self):
        self.assertEqual(participants("Notes: agenda\nAnna: Hello\n[09:04] **Theo:** Hi\nANNA: Bye"),
                         ["Anna", "Theo"])

    def test_progress_is_scoped_and_cleared_on_failure(self):
        headers = {"X-Meeting-Progress": "a"*32}

        @track_progress
        def fail():
            progress(3)
            client = app.test_client()
            self.assertIsNone(client.get("/progress").json["step"])
            self.assertEqual(client.get("/progress", headers=headers).json["step"], 3)
            raise RuntimeError()

        with app.test_request_context("/extract", headers=headers):
            with self.assertRaises(RuntimeError):
                fail()
        self.assertIsNone(app.test_client().get("/progress", headers=headers).json["step"])

    def test_export_separates_pending_and_treats_formulas_as_text(self):
        m = Meeting(title="Launch", items=[dict(task="=1+1", resolved=True),
                                          dict(task="Private draft", resolved=False)])
        book = load_workbook(render_file(m, "xlsx"))
        self.assertEqual(book.active["A4"].value, "Unresolved items")
        self.assertEqual(book.active["A6"].value, "Private draft")
        self.assertEqual(book.active["D6"].value, "Pending")
        self.assertEqual(book.active["A2"].data_type, "s")
        self.assertEqual(book.active["A2"].value, "=1+1")
        m.items[0].resolved = False
        for ext in ("pdf", "xlsx", "docx"):
            self.assertGreater(len(render_file(m, ext).getvalue()), 500)
        m.items[0].removed = True
        book = load_workbook(render_file(m, "xlsx"))
        self.assertEqual(book.active["A1"].value, "Removed items")
        self.assertEqual(book.active["D3"].value, "Removed")
        self.assertEqual(book.active["A5"].value, "Unresolved items")
        from docx import Document
        doc = Document(render_file(m, "docx"))
        self.assertEqual([t.rows[1].cells[3].text for t in doc.tables], ["Removed", "Pending"])
        m.items.clear()
        self.assertEqual(app.test_client().post("/follow-up/pdf", json=m.model_dump()).status_code, 400)
