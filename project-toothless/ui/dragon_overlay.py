"""Original copper-and-jade crest dragon, or user-provided PNG cycles."""
import math
import random
import time
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QColor, QCursor, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget
import config as c

WIDTH = 120  # logical pixels including room for the flame
FLIGHT_SECONDS = 6.0
WALK_SPEED = 46  # pixels per second, set to zero to rest between flights

STATES = {"FLYING": "fly", "IDLE_HOVER": "idle", "LISTENING": "listen",
          "FIRING": "fire", "REJECTED": "rejected"}


class Dragon(QWidget):
    change = pyqtSignal(str)

    def __init__(self):
        f = Qt.WindowType
        super().__init__(None, f.FramelessWindowHint | f.WindowStaysOnTopHint |
                         f.Tool | f.WindowTransparentForInput | f.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(WIDTH, round(WIDTH * 200 / 320))
        self.frames = {}
        for state, folder in STATES.items():
            images = sorted((c.ASSETS / "sprites" / folder).glob("*.png"))
            self.frames[state] = [p for p in map(lambda x: QPixmap(str(x)), images)
                                  if not p.isNull()]
        self.checking = False
        self.direction = -1
        self.location = .84
        self.walk_target = .45
        self.walk_after = 3.
        self.walking = False
        self.stride = 0.
        self.in_air = False
        self.t = self.flight_end = self.until = self.start = 0.
        self.state = "IDLE_HOVER"
        self.lift = 0.
        self.armed = True
        self.last = time.monotonic()
        self.change.connect(self.set_state)
        self.tick()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(60)

    def take_off(self):
        if self.in_air:
            return
        self.in_air = True
        self.burst_at = (self.t + random.uniform(2.5, 4.35)
                         if random.random() < .45 else math.inf)
        self.walking = False
        self.origin = self.location
        self.destination = (random.uniform(.02, .23) if self.origin >= .5
                            else random.uniform(.77, .98))
        self.direction = 1 if self.destination > self.origin else -1
        self.altitude = random.uniform(.53, .82)
        self.flight_end = self.t + FLIGHT_SECONDS
        self.armed = False

    def set_state(self, state):
        if state in ("CHECKING", "CHECKED"):
            self.checking = state == "CHECKING"
            self.update()
            return
        if state == "LISTENING":
            self.take_off()
        elif state not in ("FIRING", "REJECTED"):
            return
        if self.state == "FIRING" and self.t < self.until and state != "FIRING":
            return
        self.state = state
        self.start = self.t
        self.until = self.t + {"LISTENING": 2.4, "REJECTED": .85, "FIRING": 1.15}[state]
        if state == "FIRING" and (c.ASSETS / "sounds/fire.wav").exists():
            import winsound
            winsound.PlaySound(str(c.ASSETS / "sounds/fire.wav"),
                               winsound.SND_ASYNC | winsound.SND_FILENAME)

    def tick(self):
        now = time.monotonic()
        dt = min(.12, now - self.last)
        self.t += now - self.last
        self.last = now
        screen = QApplication.primaryScreen().availableGeometry()
        w, h = self.width(), self.height()
        span = max(0, screen.width() - w - 16)
        y = screen.bottom() + 1 - h - 2
        if self.t >= self.until:
            self.state = "FLYING" if self.t < self.flight_end else "IDLE_HOVER"
        self.walking = False
        if self.in_air:
            u = min(1., max(0., 1 - (self.flight_end - self.t) / FLIGHT_SECONDS))
            self.location = self.origin + (self.destination - self.origin) * u*u*(3-2*u)
            self.lift = math.sin(math.pi*u)**2
            y -= max(0, y-screen.top()) * self.altitude * self.lift * (.88 + .12*math.sin(5*math.pi*u))
            if u >= 1:
                self.in_air = False
                self.lift = 0.
                self.rest()
        elif self.state == "IDLE_HOVER" and self.t >= self.walk_after and WALK_SPEED > 0 and span:
            delta = self.walk_target - self.location
            distance = min(abs(delta)*span, dt*WALK_SPEED)
            self.direction = 1 if delta > 0 else -1
            self.location += self.direction * distance/span
            self.stride += distance * math.pi / 10
            self.walking = True
            if abs(self.walk_target-self.location)*span < 1:
                self.rest()
        x = round(screen.left() + 8 + span*self.location)
        y = round(y)
        pos = QCursor.pos()
        px, py = pos.x() - x, pos.y() - y
        if not (-3 <= px < w+3 and -3 <= py < h+3):
            self.armed = True
        if self.armed and 0 <= px < w and 0 <= py < h:
            # Transparent pixels pass through without triggering a burst.
            mask = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
            mask.fill(0)
            self.render_frame(mask)
            if mask.pixelColor(px, py).alpha() > 32:
                self.armed = False
                self.take_off()
                self.set_state("FIRING")
        if self.in_air and self.t >= self.burst_at:
            self.burst_at = math.inf
            if self.state != "FIRING":
                self.set_state("FIRING")
        self.move(round(x), round(y))
        if hasattr(self, "timer"):
            interval = 25 if self.walking or self.state != "IDLE_HOVER" else 60
            if self.timer.interval() != interval:
                self.timer.setInterval(interval)
        self.update()

    def rest(self):
        self.walking = False
        self.walk_after = self.t + random.uniform(3, 7)
        self.walk_target = (random.uniform(.03, .39) if self.location >= .5
                            else random.uniform(.61, .97))

    def paintEvent(self, event):
        self.render_frame(self)
        if self.checking:
            p = QPainter(self)
            try:
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                p.setPen(QPen(QColor("#123442"), 1))
                for i in range(3):
                    p.setBrush(QColor("#ffb253" if i == int(self.t*6)%3 else "#67deba"))
                    p.drawEllipse(48+9*i, 4, 7, 7)
            finally:
                p.end()

    def render_frame(self, target):
        p = QPainter(target)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self.direction < 0:
                p.translate(self.width(), 0)
                p.scale(-1, 1)
            frames = self.frames[self.state]
            if frames:
                index = int((self.t-self.start)*25) if self.state != "IDLE_HOVER" else 0
                pic = frames[index % len(frames)]
                p.drawPixmap(self.rect(), pic)
            else:
                p.scale(self.width()/320, self.height()/200)
                p.translate(0, 51)
                self.draw_dragon(p)
        finally:
            p.end()

    def draw_dragon(self, p):
        ink, jade, gold = "#123442", "#20978a", "#ffb253"
        extension = min(1., self.lift * 5)
        phase = -0.85 + extension * (.85 + math.sin(self.t*12))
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
            p.rotate(15*phase + (11 if far else 0))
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
        tail = 124 + extension * (-21 + 16*math.sin(5*self.t))
        shape(jade, (119,105), (62,143,43,tail+13,29,tail),
              (39,tail+37,82,157,137,125))
        shape(gold,(33,tail+7),(13,tail+3),(21,tail-4),(12,tail-17),(38,tail-5))
        for i, x in enumerate((103,146)):
            p.save()
            if self.walking:
                angle = self.stride + i*math.pi
                p.translate(8*math.cos(angle), -7*max(0., math.sin(angle)))
            shape("#136b6b",(x,122),(x-4,147),(x+17,145),(x+11,139),(x+16,124))
            p.restore()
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
