import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory
from pathlib import Path
import config
import numpy as np
import config as c
from core import tools, macros
from core.biometrics import unit, Speaker
from core.ears import Ears, after_wake
from core.brain import Brain


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for p in (patch.object(c, "DATA", self.root/"data"),
                  patch.object(tools, "HOME", self.root)):
            p.start()
            self.addCleanup(p.stop)
        self.brain = Brain.__new__(Brain)
        self.brain.client = Mock()
        self.brain.history = []
        self.step = {"tool": "open_application", "args": {"app_name": "chrome"}}

    def test_cosine(self):
        speaker = Speaker.__new__(Speaker)
        speaker.embed = lambda _: unit([3, 4])
        self.assertTrue(speaker.verify(None, [6, 8], .99))
        self.assertFalse(speaker.verify(None, [4, -3], .75))
        with self.assertRaises(ValueError):
            unit([0, 0])

    def test_gate(self):
        ears = Ears.__new__(Ears)
        ears.owner, ears.speaker, ears.stt = None, Mock(), Mock()
        ears.speaker.score.return_value = 0.1
        state = Mock()
        self.assertIsNone(ears.recognize(None, state))
        state.assert_called_with("REJECTED")
        ears.stt.transcribe.assert_not_called()

    def test_wake(self):
        tools.dispatch("update_wake_word", {"new_wake_word": "Hey Shadow!"})
        wake = c.settings()["wake_word"]
        self.assertEqual(after_wake("Hey, Shadow, Open a.pdf.", wake), "Open a.pdf")
        self.assertIsNone(after_wake("Hey Shadowy, hello", wake))
        self.assertIsNone(after_wake("toothless, hello", wake))

    def test_save_and_play(self):
        import json
        plan = {"save_as":"Study Time","reply":"","steps":[{"op":"launch","args":["chrome"]}]*2}
        self.brain.client.chat.return_value = NS(message=NS(content=json.dumps(plan)))
        with patch.object(tools,"confirm"), patch("controllers.windows.launch",return_value="OK") as run:
            self.brain.respond("teach study time", Mock())
            run.assert_not_called()
            self.assertEqual(self.brain.respond("Study time!", Mock()), "OK. OK")
            self.assertEqual(run.call_count, 2)
        self.brain.client.chat.assert_called_once()
        macros.create_macro("original test", [self.step])
        macros.delete_macro("original test")
        self.assertIsNone(macros.match("original test"))

    def test_invalid_later_step(self):
        with patch.object(tools, "dispatch") as run, self.assertRaises(KeyError):
            macros.play([self.step, {"tool": "create_macro", "args": {}}])
        run.assert_not_called()

    def test_disallowed(self):
        with self.assertRaises(PermissionError):
            tools.search_web("test")
        for value in ("Downloads/../Windows", "C:/Windows", "Documents/.. ", "/tmp"):
            with self.assertRaises(ValueError):
                tools.folder(value)
        with self.assertRaises(ValueError):
            tools.dispatch("press_shortcut", {"keys": ["win", "r"]})

    @patch.object(tools, "confirm")
    def test_move(self, confirm):
        src = self.root / "Downloads"
        src.mkdir()
        file = src / "a.PDF"
        file.write_text("ok")
        tools.move_files_by_extension(".pdf", "Downloads", "Documents/Study")
        confirm.assert_called_once()
        self.assertEqual((self.root/"Documents/Study/a.PDF").read_text(), "ok")
        file.write_text("new")
        with self.assertRaises(ValueError):
            tools.move_file("a.PDF", "Downloads", "Documents/Study")
        self.assertTrue(file.exists())
