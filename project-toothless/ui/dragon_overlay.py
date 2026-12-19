"""Original copper-and-jade crest dragon, or user-provided PNG cycles."""
import math
import random
import time
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget
import config as c

STATES = {"FLYING": "fly", "IDLE_HOVER": "idle", "LISTENING": "listen",
          "FIRING": "fire", "REJECTED": "rejected"}


class Dragon(QWidget):
    change = pyqtSignal(str)

    def __init__(self):
        f = Qt.WindowType
        super().__init__(None, f.FramelessWindowHint | f.WindowStaysOnTopHint |
                         f.Tool | f.WindowTransparentForInput | f.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(320, 200)
        self.frames = {}
        for state, folder in STATES.items():
            images = sorted((c.ASSETS / "sprites" / folder).glob("*.png"))
            self.frames[state] = [p for p in map(lambda x: QPixmap(str(x)), images)
                                  if not p.isNull()]
        self.x, self.y = 120., 120.
        self.direction = 1
        self.t = 0.
        self.last = time.monotonic()
        self.change.connect(self.set_state)
        self.set_state("FLYING")
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

    def set_state(self, state):
        self.state = state
        self.start = self.t
        self.until = self.t + {"FLYING": random.uniform(6, 13), "IDLE_HOVER": 3,
                               "LISTENING": 3, "REJECTED": .85, "FIRING": 1.15}[state]
        if state == "FIRING" and (c.ASSETS / "sounds/fire.wav").exists():
            import winsound
            winsound.PlaySound(str(c.ASSETS / "sounds/fire.wav"),
                               winsound.SND_ASYNC | winsound.SND_FILENAME)

    def tick(self):
        now = time.monotonic()
        dt = min(.1, now-self.last)
        self.last = now
        self.t += dt
        screen = QApplication.primaryScreen().availableGeometry()
        left, right = screen.left(), screen.right()-self.width()
        top, bottom = screen.top(), screen.bottom()-self.height()
        if self.t >= self.until:
            self.set_state(("FIRING" if random.random() < .25 else "IDLE_HOVER")
                           if self.state == "FLYING" else "FLYING")
        if self.state == "LISTENING":
            pos = QCursor.pos()
            self.direction = 1 if pos.x() > screen.center().x() else -1
            self.x += (pos.x()-160-self.direction*85-self.x)*min(1, dt*4)
            self.y += (pos.y()-115-self.y)*min(1, dt*4)
        elif self.state == "FLYING":
            self.x += self.direction*dt*118
            if self.x <= left or self.x >= right:
                self.direction = 1 if self.x <= left else -1
            goal = top+(bottom-top)*(.45+.31*math.sin(.61*self.t))
            self.y += (goal-self.y)*dt*1.7
        self.x = max(left, min(right, self.x))
        self.y = max(top, min(bottom, self.y))
        self.move(round(self.x), round(self.y+4*math.sin(3*self.t)))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self.direction < 0:
                p.translate(self.width(), 0)
                p.scale(-1, 1)
            frames = self.frames[self.state]
            if frames:
                pic = frames[int((self.t-self.start)*25) % len(frames)]
                p.drawPixmap(self.rect(), pic)
            else:
                self.draw_dragon(p)
        finally:
            p.end()

    def draw_dragon(self, p):
        ink, jade, gold = "#123442", "#20978a", "#ffb253"
        phase = math.sin(self.t*8)
        def shape(color, first, *segments, edge=ink, width=2):
            path = QPainterPath(QPointF(*first))
            for seg in segments:
                if len(seg) == 2:
                    path.lineTo(*seg)
                else:
                    path.cubicTo(*seg)
            path.closeSubpath()
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor(edge), width))
            p.drawPath(path)

        def oval(x, y, w, h, color):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QRectF(x, y, w, h))

        def wing(x, y, far):
            p.save()
            p.translate(x, y)
            p.rotate(19*phase + (17 if far else 0))
            p.scale(.83 if far else 1, .66+.34*phase)
            shape("#b95943" if far else "#ef7848", (0, 0),
                  (-8,-47,-52,-85,-102,-73), (-85,-65,-63,-51,-66,-29),
                  (-46,-39,-35,-24,-34,-13), (-20,-20,-11,-9,0,0))
            shape(gold, (0,0), (-21,-47,-63,-76,-102,-73),
                  (-55,-96,-5,-59,0,0))
            p.setPen(QPen(QColor(ink), 2))
            p.drawLine(-66,-29,-40,-54)
            p.drawLine(-34,-13,-28,-42)
            p.restore()

        wing(151,108,True)
        tail = 103+16*math.sin(5*self.t)
        shape(jade, (119,105), (62,143,43,tail+13,29,tail),
              (39,tail+37,82,157,137,125))
        shape(gold,(33,tail+7),(13,tail+3),(21,tail-4),(12,tail-17),(38,tail-5))
        for x in (103,146):
            shape("#136b6b",(x,122),(x-4,147),(x+17,145),(x+11,139),(x+16,124))
        shape(jade,(80,119),(108,96,137,116,160,88),(185,103,163,146,118,136),
              (98,134,89,130,80,119))
        shape("#ffe3a4",(108,131),(145,133,151,113,161,103),
              (174,124,145,148,108,131))
        wing(135,116,False)
        p.save()
        p.translate(177,88)
        if self.state == "REJECTED":
            p.rotate(16*math.sin(10*self.t))
        ear = -51 if self.state == "LISTENING" else -30
        shape(gold,(-16,-8),(-37,ear),(-10,-20),(-6,-41),(5,-15))
        shape(jade,(-26,7),(-35,-19,7,-33,19,-8),(25,1,42,-6,38,12),
              (28,30,-16,29,-26,7))
        shape("#67deba",(-21,2),(-45,ear+9),(-42,6),(-31,14),(-16,10))
        oval(27,4,5,4,ink)
        if self.t % 4 < .13:
            oval(-6,-2,16,3,ink)
        else:
            oval(-8,-13,19,23,ink)
            oval(-6,-11,15,18,gold)
            oval(0,-10,6,16,ink)
            oval(-3,-9,5,5,"white")
        p.setPen(QPen(QColor(ink),2))
        p.drawLine(16,15,36,12)
        if self.state == "FIRING":
            p.translate(35,12)
            p.scale(.8+.17*math.sin(23*self.t), 1+.12*phase)
            shape("#8043ec",(0,0),(26,-10,39,-33,82,-21),(66,-10),
                  (103,-4),(76,6),(94,19),(39,29,35,12,0,0),edge="#bb90ff")
            shape("#64ecff",(0,0),(31,-7,52,-14,74,-4),(56,1),(71,11),
                  (33,12,19,3,0,0),edge="#bcffff")
            oval(18,-3,32,6,"white")
        p.restore()
