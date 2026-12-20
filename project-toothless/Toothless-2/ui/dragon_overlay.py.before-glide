"""Obsidian • drop-in Toothless 2 overlay. All coordinates are logical pixels."""
from pathlib import Path
from PyQt6.QtGui import QRadialGradient, QPolygonF
import math
import random
import time
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QColor, QCursor, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget
import config as c

WIDTH = 224  # transparent canvas; resting dragon is 136 pixels wide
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
        self.setFixedSize(WIDTH, 186)
        folder = Path(__file__).resolve().parent / "obsidian"
        def asset(name):
            pic = QPixmap(str(folder / (name+".png")))
            if pic.isNull():
                raise FileNotFoundError(str(folder / name))
            return pic
        self.source = asset("portrait")
        fly, act = asset("flight"), asset("action")
        self.poses = {
            "alert":fly.copy(0,176,630,366),
            "high":fly.copy(635,52,620,451),
            "spread":fly.copy(0,778,634,229),
            "low":fly.copy(638,674,617,528),
            "roar":act.copy(13,125,606,410),
            "blast":act.copy(620,181,634,275),
            "step":act.copy(9,798,600,285),
            "stride":act.copy(640,798,604,285),
        }
        self.outline = silhouette()
        self.near = 0.
        self.look = 0.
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
        self.near = max(0., 1 - math.hypot(px-112,py-145)/200)
        self.look = max(-1., min(1., (px-112)/80))
        if not (-3 <= px < w+3 and -3 <= py < h+3):
            self.armed = True
        if self.armed and self.state != "FIRING" and 0 <= px < w and 0 <= py < h:
            # Transparent pixels pass through without triggering a burst.
            mask = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
            mask.fill(0)
            self.render_frame(mask, hit=True)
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

    def render_frame(self, target, hit=False):
        p = QPainter(target)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.setPen(Qt.PenStyle.NoPen)
            p.translate(112,0)
            t = self.t
            fire = self.state == "FIRING"
            def sprite(key, width, cx, cy):
                pic = self.poses[key]
                h = width*pic.height()/pic.width()
                p.drawPixmap(QRectF(cx-width/2,cy-h/2,width,h),pic,QRectF(pic.rect()))
            if self.in_air:
                # Pose offsets align the eyes across the three wing beats.
                phase = (t*1.76)%1
                y = 69 + 3.8*math.sin(phase*math.tau-1.3)
                p.translate(0,y)
                p.rotate(6*self.direction*math.sin(math.pi*self.lift))
                if fire:
                    sprite("blast",204,0,4)
                    if not hit:
                        self.flame(p,0,5)
                elif phase < .29 or phase > .88:
                    sprite("high",160,0,-8)
                elif .43 < phase < .73:
                    sprite("low",150,0,38)
                else:
                    sprite("spread",211,0,11)
            elif fire:
                sprite("roar",140,0,137)
                if not hit:
                    self.flame(p,2,148)
            elif self.walking:
                p.scale(self.direction,1)
                sprite("step" if math.sin(self.stride)>0 else "stride",
                       154,0,148-2.2*abs(math.sin(self.stride)))
            else:
                # Keep the actual source pixels for the portrait. Only the surrounding
                # background is clipped. Look and blink are separate light effects.
                p.save()
                if self.state=="REJECTED":
                    p.translate(3*math.sin(18*t),0)
                p.translate(-68,184-360*136/640 - 1.2*(1+math.sin(t*2.35)))
                p.scale(136/640,136/640)
                p.setClipPath(self.outline)
                p.drawPixmap(0,0,self.source)
                if not hit:
                    for x,y in [(271,146),(366,145)]:
                        if t%4.7 > 4.57:
                            p.setBrush(QColor(13,17,22,235))
                            p.drawEllipse(QPointF(x,y),8,5)
                        else:
                            self.glow(p,x+2*self.look,y,13+13*self.near,
                                      QColor(255,116,12,round(65+155*self.near)))
                            p.setBrush(QColor(255,217,117,200))
                            p.drawEllipse(QPointF(x+3*self.look,y-1),1.9,3.8)
                p.restore()
            if self.checking and not hit:
                p.resetTransform()
                for i in range(3):
                    x=101+i*11
                    self.glow(p,x,18,7,QColor(255,144,46,190))
                    p.setBrush(QColor("#fff5cd" if i==int(t*7)%3 else "#e7832f"))
                    p.drawEllipse(QPointF(x,18),2.5,2.5)
        finally:
            p.end()

    @staticmethod
    def glow(p,x,y,r,color):
        gradient=QRadialGradient(QPointF(x,y),r)
        gradient.setColorAt(0,color)
        gradient.setColorAt(1,QColor(color.red(),color.green(),color.blue(),0))
        p.setBrush(gradient)
        p.drawEllipse(QPointF(x,y),r,r)

    def flame(self,p,x,y):
        age = self.t-self.start
        envelope=max(0.,min(1.,age*8+.09,(self.until-self.t)*5))
        p.save()
        p.translate(x,y)
        p.scale(self.direction,1)
        p.rotate(40 if self.in_air else -12)
        self.glow(p,0,0,28,QColor(255,94,5,190))
        for i in range(50,-1,-1):
            u=i/51
            distance=93*u*envelope
            swirl=math.sin(u*14-self.t*21)*u*3 + math.sin(u*31-self.t*34)*u*1.7
            height=swirl-8*u*u
            width=(3+10*math.sin(u*math.pi)**.8)*(1+.16*math.sin(self.t*43-i))*envelope
            if width<.2:
                continue
            self.glow(p,distance,height,width*1.45,QColor(255,50,0,75))
            self.glow(p,distance,height,width*.82,QColor(255,171,12,165))
            if u < .74:
                self.glow(p,distance,height,width*.48,QColor(255,250,180,255))
        for i in range(95):
            u=(age*2.3+i*.618)%1
            dx=91*u*envelope
            dy=math.sin(10*u-16*self.t)*u*3 + math.sin(i*16+u*4)*(1+8*u)
            color=QColor(255,round(240-138*u),round(170*(1-u)**3),round(220*(1-u)))
            p.setBrush(color)
            p.drawEllipse(QPointF(dx,dy), (2+5*u)*envelope,1.5*(1-u)+.55)
        for i in range(32):
            u=(age*1.65+i*.618)%1
            xx=u*100*envelope
            yy=(i%9-4)*u*3.5-17*u*u+math.sin(i*17+u*8)*3*u
            p.setBrush(QColor(255,185+i%65,64,int(255*(1-u))))
            p.drawEllipse(QPointF(xx,yy),1.8,.65)
        p.restore()


def silhouette():
    # Vector matte in the uploaded 640 x 360 still, with gaps below both wings.
    path=QPainterPath()
    def contour(data):
        pts=[QPointF(*map(float,pt.split(","))) for pt in data.split()]
        path.addPolygon(QPolygonF(pts))
        path.closeSubpath()
    contour("""0,194 10,185 5,174 19,190 44,178 66,151 86,124 98,114 109,112
    96,120 86,141 99,145 113,140 140,123 154,114 165,113 144,130 172,133
    204,130 226,124 249,116 245,110 257,115 249,103 262,106 248,86 251,71
    263,55 257,26 265,31 274,44 285,75 298,88 313,78 319,83 324,65 332,38
    331,62 339,36 340,68 349,45 348,69 358,59 356,76 387,58 408,47 432,18
    420,58 402,100 393,111 415,109 431,89 433,109 425,120 456,126 482,140
    519,146 503,132 514,134 541,150 565,156 532,121 552,129 580,154 605,185
    620,197 632,215 640,240 640,307 632,309 640,323 625,314 640,343 613,331
    616,353 607,341 591,327 586,335 555,318 539,321 517,337 519,324 531,312
    552,303 560,287 550,258 528,210 500,210 475,204 454,208 466,240 462,258
    432,270 449,292 485,302 493,317 449,313 417,310 404,278 390,288 361,295
    336,291 318,300 302,291 282,307 270,299 253,315 230,310 216,316 220,307
    199,314 211,298 247,286 204,290 145,289 118,281 125,297 155,306 174,329
    127,319 111,327 104,351 95,330 93,357 80,337 59,344 57,355 47,339 33,350
    17,356 18,341 0,350""")
    contour("""121,271 129,243 147,205 160,197 185,201 226,196 256,212 242,239
    237,261 243,278 226,272 230,278 209,270 216,279 193,275 199,281 157,278""")
    contour("569,299 580,289 590,301 582,312")
    return path
