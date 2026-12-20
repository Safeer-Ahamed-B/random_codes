"""Edge-to-edge gliding dragon. No walking state or leg rig."""
import math
import random
import time
from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QImage, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget
import config as c

SLEEP_SECONDS = 18.0  # set to 0 for interaction-only flights
FLIGHT_SECONDS = 6.2
WAKE = .84
SETTLE = 2.25
STATES = ("FLYING","LISTENING","IDLE_HOVER","REJECTED","FIRING")


def ease(t):
    t = max(0.,min(1.,t))
    return t*t*t*(10+t*(6*t-15))


def forward(u):
    # Build speed over the first half-second. Match the original path
    # and its derivatives smoothly before the descent.
    return ease(u) + 10*u*u*max(0.,1-u/.58)**3


class Dragon(QWidget):
    change = pyqtSignal(str)

    def __init__(self):
        f = Qt.WindowType
        super().__init__(None, f.FramelessWindowHint | f.WindowStaysOnTopHint |
                         f.Tool | f.WindowTransparentForInput | f.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(248,242)
        def load(name):
            path=Path(__file__).resolve().parent/"glide"/(name+".png")
            pic=QPixmap(str(path))
            if pic.isNull():
                raise FileNotFoundError(path)
            return pic
        rest, sky, fire = map(load, ("rest","sky","fire"))
        # Source rectangles, display width, anchor height above the lower edge.
        self.poses = {
            "sleep": (rest.copy(634,868,620,260),139,0),
            "low": (rest.copy(14,843,610,289),139,0),
            "sit": (rest.copy(628,194,624,401),139,0),
            "brake": (rest.copy(10,9,599,595),142,0),
            "up": (sky.copy(0,10,625,445),175,0),
            "raise": (sky.copy(629,160,623,295),175,0),
            "glide": (sky.copy(0,828,625,196),175,0),
            "down": (sky.copy(629,878,625,355),175,59),
            "roar": (fire.copy(13,125,606,410),140,0),
            "blast": (fire.copy(620,181,634,275),182,0),
        }
        self.t=self.start=self.until=0.
        self.last=time.monotonic()
        self.state="IDLE_HOVER"
        self.checking=self.in_air=False
        self.armed=True
        self.location=1.
        self.direction=-1
        self.departure=None
        self.next_trip=SLEEP_SECONDS or math.inf
        self.altitude=.56
        self.burst_at=math.inf
        self.change.connect(self.set_state)
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.tick()
        self.timer.start(40)

    def take_off(self):
        if self.departure is not None:
            return
        self.departure=self.t
        self.direction=1 if self.location<.5 else -1
        self.origin=self.location
        self.altitude=random.uniform(.42,.65)
        self.burst_at=self.t+WAKE+random.uniform(1.9,3.7) if random.random()<.45 else math.inf
        self.armed=False

    def set_state(self,state):
        if state in ("CHECKING","CHECKED"):
            self.checking=state=="CHECKING"
            self.update()
            return
        if state in ("LISTENING","FLYING"):
            self.take_off()
        if state=="FIRING":
            self.state="FIRING"
            self.start=self.t
            self.until=self.t+1.15
            if self.departure is None:
                self.next_trip=max(self.next_trip,self.until+1)
            sound=c.ASSETS/"sounds/fire.wav"
            if sound.exists():
                try:
                    import winsound
                    winsound.PlaySound(str(sound),winsound.SND_ASYNC|winsound.SND_FILENAME)
                except (ImportError,RuntimeError):
                    pass
        self.update()

    def tick(self):
        now=time.monotonic()
        self.t+=max(0.,now-self.last)
        self.last=now
        if self.t>=self.next_trip and self.departure is None:
            self.take_off()
        area=QApplication.primaryScreen().availableGeometry()
        elapsed=0. if self.departure is None else self.t-self.departure-WAKE
        self.u=max(0.,min(1.,elapsed/FLIGHT_SECONDS))
        self.in_air=0<self.u<1
        if self.departure is not None:
            # Acceleration and velocity both vanish at the endpoints.
            self.location=self.origin+self.direction*forward(self.u)
            if elapsed>=FLIGHT_SECONDS+SETTLE:
                self.location=round(self.location)
                self.departure=None
                self.next_trip=self.t+(SLEEP_SECONDS or math.inf)
        if self.t>=self.until:
            self.state="FLYING" if self.in_air else "IDLE_HOVER"
        if self.in_air and self.t>=self.burst_at:
            self.burst_at=math.inf
            if self.state!="FIRING":
                self.set_state("FIRING")
        self.elapsed=elapsed
        room=max(0,area.height()-self.height())
        envelope=math.sin(math.pi*self.u)**2
        wave=1+.045*math.sin(4*math.pi*self.u)
        lift=room*self.altitude*envelope*wave
        if self.u<.45:
            # Ease the climb in after horizontal acceleration. Account for
            # both the window motion and the original 69 px wing clearance.
            blend=ease(self.u/.45)
            run=max(0,area.width()-self.width()+68)*forward(self.u)
            shallow=min(run*.17,room*self.altitude+69)
            height=shallow*(1-blend)+(lift+69)*blend
            self.clearance=min(69.,height)
            lift=height-self.clearance
        else:
            self.clearance=69.
        x=area.left()-34+(area.width()-self.width()+68)*self.location
        y=area.bottom()+1-self.height()-2-lift
        self.move(round(x),round(y))
        self.fraction=QPointF(x-round(x),y-round(y))
        pos=QCursor.pos()-self.pos()
        if not self.rect().adjusted(-4,-4,4,4).contains(pos):
            self.armed=True
        if self.armed and self.rect().contains(pos) and self.state!="FIRING":
            mask=QImage(self.size(),QImage.Format.Format_ARGB32_Premultiplied)
            mask.fill(0)
            self.render_frame(mask,True)
            if mask.pixelColor(pos).alpha()>64:
                self.armed=False
                self.take_off()
                self.set_state("FIRING")
        interval=16 if self.departure is not None or self.state=="FIRING" else 40
        if self.timer.interval()!=interval:
            self.timer.setInterval(interval)
        self.update()

    def paintEvent(self,event):
        self.render_frame(self)

    def layers(self):
        """Timed transitions at paw contact. Reverse the poses on takeoff."""
        if self.departure is None:
            return [("sleep",1.)]
        e=self.elapsed
        if e<=0 or e>=FLIGHT_SECONDS:
            t=-e/WAKE if e<=0 else (e-FLIGHT_SECONDS)/SETTLE
            for start,end,a,b in ((0,.24,"brake","sit"),(.24,.62,"sit","low"),(.62,1,"low","sleep")):
                if t<=end:
                    k=ease(((t-start)/(end-start)-.5)*4+.5)
                    return [(a,1-k),(b,k)]
            return [("sleep",1.)]
        u=self.u
        # Lift paws before wingbeats, glide in and flare before touchdown.
        airborne=ease((u-.012)/.035)*ease((.921-u)/.029)
        if u<.118:
            # Hold the wings out for the initial skim, then lift for a beat.
            raised=ease((u-.073)/.045)
            return [("brake",1-airborne),("glide",airborne*(1-raised)),
                    ("up",airborne*raised)]
        if u>.72:
            return [("glide",airborne),("brake",1-airborne)]
        phase=(max(0.,u-.118)*10)%1
        if self.clearance<64 and u<.45:
            # Keep wing tips above the taskbar on small screens.
            phase=min(phase, .32) if phase<.5 else max(phase,.68)
        cycle=("up","raise","glide","down","glide","raise","up")
        i=int(phase*6)
        mix=ease((phase*6-i-.56)/.44)
        glide=ease((u-.665)/.03)
        return [("brake",1-airborne),(cycle[i],airborne*(1-mix)*(1-glide)),
                (cycle[i+1],airborne*mix*(1-glide)),("glide",airborne*glide)]

    def render_frame(self,target,hit=False):
        p=QPainter(target)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.setPen(Qt.PenStyle.NoPen)
            p.translate(self.fraction)
            p.translate(124,239)
            p.scale(self.direction,1)
            u=self.u
            p.translate(0,-self.clearance*ease((1-u)/.20))
            pitch=-9*math.sin(math.tau*u) - 11*math.sin(math.pi*max(0,min(1,(u-.82)/.18)))**2
            p.rotate(pitch*ease(u/.12)*ease((1-u)/.12))
            if self.state=="FIRING":
                key="blast" if self.in_air else "roar"
                pic,w,_=self.poses[key]
                h=w*pic.height()/pic.width()
                p.drawPixmap(QRectF(-w/2,-h,w,h),pic,QRectF(pic.rect()))
                if not hit:
                    self.flame(p,0,-h*(.49 if self.in_air else .38))
            else:
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
                for key,weight in self.layers():
                    if weight<=0:
                        continue
                    pic,w,bottom=self.poses[key]
                    h=w*pic.height()/pic.width()
                    if key=="sleep":
                        h+=1.25*math.sin(self.t*1.85)
                    if key=="brake":
                        h-=5*math.exp(-((self.elapsed-FLIGHT_SECONDS-.12)/.09)**2)
                    p.setOpacity(weight)
                    p.drawPixmap(QRectF(-w/2,bottom-h,w,h),pic,QRectF(pic.rect()))
                p.setOpacity(1)
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            if self.checking and not hit:
                for i in range(3):
                    p.setBrush(QColor("#fff5cd" if i==int(self.t*7)%3 else "#e7832f"))
                    p.drawEllipse(QPointF(-10+i*10,-78),2.4,2.4)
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
        p.scale(1,1)
        p.rotate(-12 if self.in_air else -16)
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


