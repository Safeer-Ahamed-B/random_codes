"""Offline tests. All Windows launches and inference are mocked."""
import os
import json
import tempfile
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from contextlib import ExitStack
from datetime import datetime, timedelta
import config as c
from controllers import explorer, coding
from core import language as lang, tools, agent
from core.brain import Brain, choose_plan, direct_browser


class Upgrade(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.root=Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        for obj,name,value in [(tools,"HOME",self.root),(c,"DATA",self.root/"data"),
                               (explorer,"PLACES",self.root/"private"/"places.json"),
                               (tools,"confirm",Mock()),(agent,"cancel",__import__("threading").Event())]:
            stack.enter_context(patch.object(obj,name,value))
        self.start=stack.enter_context(patch.object(os,"startfile",create=True))
        self.launch=stack.enter_context(patch("subprocess.Popen"))
        stack.enter_context(patch.dict(os.environ,{"SystemRoot":str(self.root)}))
        self.downloads=self.root/"Downloads"
        self.downloads.mkdir()
        self.brain=Brain.__new__(Brain)
        self.brain.client=Mock()
        self.brain.history=[]
        self.state=Mock()

    def say(self,text):
        return self.brain.respond(text,self.state)

    def test_languages(self):
        for phrase in ("Open Downloads.","டவுன்லோட்ஸ் ஃபோல்டரை திற","Downloads folder ah open pannu"):
            self.say(phrase)
            self.start.assert_called_with(str(self.downloads),"explore")
        self.assertEqual(self.start.call_count,3)
        self.brain.client.chat.assert_not_called()

    def test_drive(self):
        for text,expected in [("open D drive","D:/"),(r"open D:\Art and Design",r"D:\Art and Design")]:
            self.assertEqual(lang.direct(text)["steps"][0]["args"],[expected])

    def test_bad_paths(self):
        for path in ("Downloads/../secret",r"\\host\share","Downloads/a:stream","Downloads/con","Downloads/*.pdf"):
            with self.assertRaises(ValueError):
                explorer.resolve(path)
        self.say("open Downloads/..")
        self.start.assert_not_called()

    def test_places(self):
        self.say("Remember that my college project is located in Downloads")
        self.assertIn("college project",explorer.places())
        self.say("open my college project")
        self.start.assert_called_once_with(str(self.downloads),"explore")
        self.say("forget folder college project")
        self.assertEqual(explorer.places(),{})
        self.assertTrue(self.downloads.exists())

    def test_search(self):
        old=self.downloads/"old.pdf"
        old.touch()
        t=(datetime.now()-timedelta(days=1)).replace(hour=12).timestamp()
        os.utime(old,(t,t))
        new=self.downloads/"sub"/"report.PDF"
        new.parent.mkdir()
        new.touch()
        (self.downloads/"report.pdf.exe").touch()
        self.assertIn(str(new),self.say("find my latest pdf in downloads"))
        self.assertEqual(self.launch.call_args.args[0][-1],str(new))
        self.say("nethu download panna pdf kaatu")
        self.assertEqual(self.launch.call_args.args[0][-1],str(old))
        self.start.assert_not_called()

    def test_named_search(self):
        self.assertEqual(lang.direct("find files named assignment in Downloads")["steps"][0]["args"],["Downloads","assignment","any"])

    def test_compound(self):
        self.say("create a folder named Study on desktop and open it")
        self.assertTrue((self.root/"Desktop"/"Study").is_dir())
        self.start.assert_called_once()
        tools.confirm.assert_called_once()

    def test_no_shell(self):
        with self.assertRaises(ValueError):
            agent.run(lang.plan(lang.step("folder","Desktop/Study"),lang.step("shell","dir")),None,self.state)
        self.assertFalse((self.root/"Desktop").exists())

    def test_routine(self):
        plan=lang.plan(lang.step("folder","Desktop/Test"))
        plan["save_as"]="desktop test"
        self.brain.client.chat.return_value.message.content=json.dumps(plan)
        self.say("Please prepare my Test directory on the desktop")
        self.assertTrue((self.root/"Desktop"/"Test").is_dir())

    def test_web(self):
        with patch("webbrowser.open",return_value=True) as browser:
            self.assertIn("off",direct_browser("open youtube"))
            browser.assert_not_called()
            with patch.object(c,"settings",return_value={"allow_web":True}):
                self.assertIsNone(direct_browser("what is a stack"))
                direct_browser("open youtube")
                browser.assert_called_once_with("https://www.youtube.com/",new=2)
                with patch.object(agent,"ask",return_value=lang.plan(lang.step("search","google","private"))):
                    self.assertIn("No web",choose_plan(None,"explain stacks",[]))

    def test_coder(self):
        self.brain.client.chat.return_value.message.content=json.dumps({"source":"raise Exception('never run')"})
        self.say("write a Python program to sort numbers in Desktop/Sorter")
        self.assertTrue((self.root/"Desktop"/"Sorter"/"main.py").exists())
        self.assertEqual(self.brain.client.chat.call_args.kwargs["model"],"qwen2.5-coder:7b")
        with self.assertRaises(ValueError):
            coding.destination("Desktop/Sorter")

    def test_bad_code(self):
        self.brain.client.chat.return_value.message.content='{"source":"def ("}'
        with self.assertRaises(ValueError):
            coding.draft(self.brain.client,"Documents/Demo","test")
        self.assertFalse((self.root/"Documents"/"Demo").exists())
        self.assertEqual(self.brain.client.chat.call_count,2)
