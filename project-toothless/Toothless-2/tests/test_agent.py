import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
import config as c
from core import agent, tools, ears, macros
from core.brain import Brain
from controllers import files, windows

def plan(*items):
    return dict(save_as="",reply="",steps=[dict(op=i[0],args=list(i[1:])) for i in items])


class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for ctx in (patch.object(tools,"HOME",self.root),patch.object(c,"DATA",self.root/"data"),
                    patch.object(tools,"confirm")):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.addCleanup(agent.cancel.clear)
        self.client=Mock()
        self.brain=Brain.__new__(Brain)
        self.brain.history=[]
        self.brain.client=self.client

    def test_english_tamil(self):
        for cmd in ("Toothless, open Calculator","தூத்தில்லச் கால்க்கிலேட்டு ஓப்பண் பண்ணு",
                    "Toothless, calculator ah thora"):
            self.assertEqual(ears.select_command([(1,cmd)],"toothless"),"open calculator")

    def test_conflict(self):
        self.assertIsNone(ears.select_command([(1,"Toothless open Calculator"),(2,"Toothless open Chrome")],"toothless"))

    def test_validate_first(self):
        for item in (("shell","run"),("folder","Desktop/../bad"),("brightness","101"),
                     ("document","Desktop/hello.exe","hi"),("shortcut","win+r")):
            with self.assertRaises(ValueError):
                agent.run(plan(("folder","Desktop/A"),item),self.client,Mock())
            self.assertFalse((self.root/"Desktop").exists())

    def test_cancel(self):
        agent.cancel.set()
        with self.assertRaises(InterruptedError):
            agent.run(plan(("folder","Desktop/A")),self.client,Mock())

    def test_decline(self):
        tools.confirm.side_effect=PermissionError()
        with self.assertRaises(PermissionError):
            agent.run(plan(("folder","Desktop/A")),self.client,Mock())
        self.assertFalse((self.root/"Desktop").exists())

    def test_documents(self):
        from docx import Document
        from openpyxl import load_workbook
        files.document("Desktop/Notes.docx","வணக்கம்")
        files.document("Desktop/A.xlsx","One,Two\nA,=1+1")
        self.assertEqual(Document(self.root/"Desktop/Notes.docx").paragraphs[-1].text,"வணக்கம்")
        self.assertEqual(load_workbook(self.root/"Desktop/A.xlsx").active["B2"].data_type,"s")
        with self.assertRaises(FileExistsError):
            files.document("Desktop/Notes.docx","hello")

    def test_project(self):
        with patch.dict(tools.APPS,{"vscode":[]}):
            files.project("Desktop/App")
            with self.assertRaises(ValueError):
                files.project("Desktop/App")
        self.assertTrue((self.root/"Desktop/App/main.py").exists())

    def test_organize(self):
        d=self.root/"Downloads"
        d.mkdir()
        (d/"a.pdf").write_text("one")
        files.organize("Downloads")
        self.assertEqual(files.latest("Downloads/Documents",".pdf"),str(d/"Documents/a.pdf"))

    def test_notes(self):
        agent.notes("remember","Buy milk")
        self.assertEqual(agent.notes("recall"),"Buy milk")
        agent.notes("forget_notes")
        self.assertEqual(agent.notes("recall"),"No notes")

    def test_direct(self):
        with patch.object(windows,"launch",return_value="Launched") as launch:
            self.brain.respond("open calculator",Mock())
            launch.assert_called_once_with("calculator")
            self.client.chat.assert_not_called()

    def test_ambiguous_app(self):
        with patch.object(windows,"catalog",return_value=[{"Name":"Paint A"},{"Name":"Paint B"}]):
            with self.assertRaises(ValueError):
                windows.launch("paint")

    def test_fire(self):
        state=Mock()
        self.brain.respond("bringing fire",state)
        state.assert_called_with("FIRING")

    def test_invalid_retry(self):
        p=plan(("folder","Desktop/Study"),("folder","Desktop/Study/Notes"))
        self.client.chat.side_effect=[NS(message=NS(content="wrong")),NS(message=NS(content=json.dumps(p)))]
        self.brain.respond("create my study folders",Mock())
        self.assertTrue((self.root/"Desktop/Study/Notes").is_dir())

    def test_old_macro(self):
        macros.create_macro("coding mode",[{"tool":"open_application","args":{"app_name":"vscode"}}])
        with patch.object(tools,"dispatch",return_value="ok") as run:
            self.brain.respond("coding mode",Mock())
            run.assert_called_once()

    def test_follow(self):
        e=ears.Ears.__new__(ears.Ears)
        e.owner=None
        e.speaker=Mock()
        e.speaker.score.return_value=.91
        e.decode_pair=lambda a:[(1,"Open calculator"),(0,"")]
        e.last_voice=0
        e.speech_start=5
        e.follow_until=6
        self.assertEqual(e.recognize(None,Mock()),"open calculator")
        e.speech_start=7
        self.assertIsNone(e.recognize(None,Mock()))

    def test_read_document(self):
        files.document("Documents/read.txt","data")
        self.client.chat.return_value=NS(message=NS(content="brief"))
        self.assertIn("brief",files.summarize(self.client,"Documents/read.txt"))
        with self.assertRaises(ValueError):
            files.open_latest("Documents",".exe")

    def test_web_off(self):
        with self.assertRaises(ValueError):
            agent.validate(plan(("search","play","songs")))

    def test_early_stop(self):
        with patch.object(windows,"launch",side_effect=FileNotFoundError("a")):
            result=agent.run(plan(("launch","a"),("folder","Desktop/Skipped")),self.client,Mock())
            self.assertIn("Stopped",result)
            self.assertFalse((self.root/"Desktop/Skipped").exists())

    def test_tamil_trigger(self):
        self.assertNotEqual(macros.phrase("வேலை நேரம்"),macros.phrase("நேரம்"))
