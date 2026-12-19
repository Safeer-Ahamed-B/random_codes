import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from ui.dragon_overlay import Dragon, QApplication, STATES


class OverlayTest(unittest.TestCase):
    def test_render(self):
        app = QApplication.instance() or QApplication([])
        dragon = Dragon()
        for state in STATES:
            dragon.set_state(state)
            dragon.tick()
            picture = dragon.grab().toImage()
            self.assertEqual(picture.pixelColor(0, 0).alpha(), 0)
            self.assertTrue(any(picture.pixelColor(x, y).alpha()
                                for x in range(0, 320, 10) for y in range(0, 200, 10)))
        dragon.close()
