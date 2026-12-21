"""Real-time 3D flight on a transparent, click-through desktop window."""
from .nest.render import Renderer, attitude
import numpy as np
import math
import time
from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QImage, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget
import config as c

SIZE = .85
SLEEP_SECONDS = 18.0  # time between low passes, zero disables them
LOOP_SECONDS = 15.2
DEPTH = .16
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
        self.setFixedSize(432,432)
        self.renderer=Renderer()
        self.ready_frame=None
        self.last_jaw=0.
        self.draw_clock=-1
        self.rotation=attitude(.26,0,0)
        self.course=-1
        self.roll=0.
        self.airtime=-WAKE
        self.t=self.start=self.until=0.
        self.last=time.monotonic()
        self.state="IDLE_HOVER"
        self.checking=self.in_air=False
        self.dots_until = 0.0
        self.location=1.
        self.direction=-1
        self.departure=None
        self.next_trip=SLEEP_SECONDS or math.inf
        self.previous=QCursor.pos()
        self.contact=False
        self.pending=False
        self.loop=False
        self.burst_at=math.inf
        self.change.connect(self.set_state)
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.tick()
        self.timer.start(40)

    def take_off(self,loop):
        if self.departure is not None:
            if loop and not self.loop:
                if self.elapsed < 2.15:
                    self.join=max(0.,self.elapsed)
                    self.loop=True
                else:
                    # Finish the approach before a fresh departure.
                    self.pending=True
            return
        self.departure=self.t
        self.origin=self.location
        self.course=1 if self.origin<.5 else -1
        self.direction=self.course
        self.loop=loop
        self.join=0.
        self.burst_at=self.t+WAKE+1.65
        self.elapsed=self.airtime=-WAKE
        self.u=0.

    def set_state(self, state):
        if state in ("CHECKING", "CHECKED"):
            self.checking = state == "CHECKING"
            self.update()
            return

        if state == "LISTENING":
            self.dots_until = self.t + 3.0
            self.update()
            return

        if state == "REJECTED":
            self.dots_until = 0.0
            self.checking = False
            self.update()
            return

        if state == "FIRING":
            self.state = "FIRING"
            self.start = self.t
            self.until = self.t + 1.15

            if self.departure is None:
                self.next_trip = max(self.next_trip, self.until + 1)

            sound = c.ASSETS / "sounds/fire.wav"

            if sound.exists():
                try:
                    import winsound
                    winsound.PlaySound(
                        str(sound),
                        winsound.SND_ASYNC | winsound.SND_FILENAME
                    )
                except (ImportError, RuntimeError):
                    pass

        self.update()



    def path(self,e):
        mid=FLIGHT_SECONDS/2
        t=e-mid
        extra=max(0.,min(LOOP_SECONDS,t)) if self.loop else 0.
        u=max(0.,min(1.,(e-extra)/FLIGHT_SECONDS))
        x=forward(u)
        h=math.sin(math.pi*u)**2
        if not self.loop:
            return x,.036*h,0.,u
        a=math.tau*t/LOOP_SECONDS
        q=math.sin(a)
        # Wider lobes carry the dragon into the upper and lower corners.
        px=.5+q*(.68-.18*q*q)
        py=.5+.49*math.sin(2*a)
        if t<0:
            h*=.036+.464*ease((e-self.join)/(mid-self.join))
            blend=ease((e-max(self.join,mid-1.6))/min(1.6,mid-self.join))
        elif t>LOOP_SECONDS:
            h*=.5
            blend=1-ease((t-LOOP_SECONDS)/1.65)
        else:
            blend=1.
        return x+(px-x)*blend,h+(py-h)*blend,DEPTH*math.cos(a)*blend,u

    def flight_pose(self,e,span,room):
        x,h,z,u=self.path(e)
        self.location=self.origin+self.course*x
        self.zoom=1/(1-z)
        self.u=u
        self.in_air=0<u<1
        remaining=FLIGHT_SECONDS+(LOOP_SECONDS if self.loop else 0.)-e
        self.air=ease((e+.52)/.81)*ease((remaining+1.25)/1.88)
        before=self.path(e-.016)
        after=self.path(e+.016)
        dx=(after[0]-before[0])*span
        dy=(after[1]-before[1])*room
        pitch=.56*math.atan2(dy,abs(dx)+.003*span)
        yaw=.31
        self.roll=0.
        if self.loop:
            a=math.tau*(e-FLIGHT_SECONDS/2)/LOOP_SECONDS
            w=ease((u-.23)/.25)*ease((.78-u)/.26)
            # The heading crosses the camera axis continuously at each turn.
            yaw+=w*(math.atan2(.32*math.sin(a),math.cos(a))-.31)
            for center,sign in [(math.pi/2,1),(3*math.pi/2,-1)]:
                self.roll+=sign*math.tau*ease((a-center+.68)/1.36)
            self.roll+=.24*math.sin(2*a)*w
        pitch*=ease(u/.17)*ease((1-u)/.16)
        self.rotation=attitude(yaw,pitch,self.roll)
        self.direction=self.course*(1 if math.cos(yaw)>=0 else -1)
        return room*h+93*ease(u/.23)*ease((1-u)/.23)

    def tick(self):
        now=time.monotonic()
        self.t+=max(0.,now-self.last)
        self.last=now
        if self.departure is None and (self.pending or self.t>=self.next_trip):
            self.take_off(self.pending)
            self.pending=False
        area=QApplication.primaryScreen().availableGeometry()
        span=max(1.,area.width()-246)
        room=max(0.,area.height()-245)
        self.zoom=1.
        self.air=0.
        self.u=0.
        self.elapsed=-WAKE
        self.in_air=False
        lift=0.
        if self.departure is not None:
            e=self.airtime=self.t-self.departure-WAKE
            lift=self.flight_pose(e,span,room)
            self.elapsed=e-(max(0.,min(LOOP_SECONDS,e-FLIGHT_SECONDS/2)) if self.loop else 0.)
            if self.elapsed>=FLIGHT_SECONDS+SETTLE:
                self.location=round(self.location)
                self.departure=None
                self.next_trip=self.t+(SLEEP_SECONDS or math.inf)
        if self.t>=self.until:
            self.state="FLYING" if self.in_air else "IDLE_HOVER"
        if self.in_air and self.t>=self.burst_at:
            self.burst_at=math.inf
            if self.state!="FIRING":
                self.set_state("FIRING")
        x=area.left()+123+span*self.location-216
        y=area.bottom()-15-lift-216
        self.move(round(x),round(y))
        self.fraction=QPointF(x-round(x),y-round(y))
        self.jaw=ease((self.t-self.start)/.13)*ease((self.until-self.t)/.16)
        self.neck=max(self.air,self.jaw*.80)
        if self.t-self.draw_clock>.09 or self.departure is not None or self.jaw or self.last_jaw:
            self.draw_clock=self.t
            self.last_jaw=self.jaw
            beat=self.t*8.7
            self.ready_frame=self.renderer.draw(self.t,beat,self.neck,self.jaw,self.rotation,1.)
        mouse=QCursor.pos()
        pos=mouse-self.pos()
        inside=False
        if (self.departure is None or not self.loop) and self.rect().contains(pos):
            mask=QImage(self.size(),QImage.Format.Format_ARGB32_Premultiplied)
            mask.fill(0)
            self.render_frame(mask,True)
            inside=mask.pixelColor(pos).alpha()>64
        if inside and not self.contact and mouse!=self.previous:
            self.take_off(True)
        self.contact=inside
        self.previous=mouse
        interval=25 if self.departure is not None or self.state=="FIRING" else 50
        if self.timer.interval()!=interval:
            self.timer.setInterval(interval)
        self.update()

    def paintEvent(self,event):
        self.render_frame(self)


    def render_frame(self,target,hit=False):
        p=QPainter(target)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.setPen(Qt.PenStyle.NoPen)
            p.translate(self.fraction)
            p.translate(216,216)
            p.scale(self.course*self.zoom*SIZE,self.zoom*SIZE)
            p.drawImage(QRectF(-128,-128,256,256),self.ready_frame)
            if self.jaw and not hit:
                tip=self.rotation@np.array([2.17,.084,0.])
                facing=self.rotation[:,0]
                factor=128*.231/(1-tip[2]*.048)
                p.save()
                p.translate(tip[0]*factor,-tip[1]*factor)
                p.rotate(-math.degrees(math.atan2(facing[1],facing[0])))
                p.scale(max(.18,math.hypot(*facing[:2])),1)
                self.flame(p,0,0)
                p.restore()
            if not hit and (
                self.checking or self.t < self.dots_until
            ):
                recognized = self.t < self.dots_until

                for i in range(3):
                    active = i == int(self.t * 7) % 3

                    if recognized:
                        color = "#b9ffca" if active else "#00e676"
                    else:
                        color = "#fff5cd" if active else "#ff8c00"

                    p.setBrush(QColor(color))
                    p.drawEllipse(
                        QPointF(-10 + i * 10, -93),
                        3.2, 3.2
                    )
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
        self.glow(p,0,0,28,QColor(255,94,5,190))
        for i in range(50,-1,-1):
            u=i/51
            distance=93*u*envelope
            swirl=math.sin(u*14-self.t*21)*u*3 + math.sin(u*31-self.t*34)*u*1.7
            height=swirl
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


