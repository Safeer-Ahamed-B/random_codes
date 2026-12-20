"""Procedurally lofted dragon. +X nose, +Y dorsal, +/-Z wings."""
import math
import numpy as np

def build():
    vertices=[]
    faces=[]
    part=0
    def grid(P,mat,wrap=True):
        m,n=P.shape[:2]
        offset=len(vertices)
        vertices.extend((*v,mat,part) for v in P.reshape(-1,3))
        for i in range(m-1):
            for j in range(n if wrap else n-1):
                a=offset+i*n+j
                b=offset+i*n+(j+1)%n
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
    def loft(points,mat=0,n=14):
        # Parallel-transport frames for swept sections.
        path=np.array([p[:3] for p in points],float)
        t=np.gradient(path,axis=0)
        t/=np.linalg.norm(t,axis=1)[:,None]
        v=np.array([0.,1.,0.]) if abs(t[0,1])<.91 else np.array([1.,0.,0.])
        rings=[]
        a=np.arange(n)*math.tau/n
        for p,d,row in zip(path,t,points):
            v=v-d*np.dot(d,v)
            v/=max(.00001,np.linalg.norm(v))
            w=np.cross(d,v)
            rings.append(p+np.outer(np.cos(a)*row[3],v)+np.outer(np.sin(a)*row[-1],w))
        grid(np.array(rings),mat)
    def oval(x,y,z,rx,ry,rz,mat=0):
        loft([(x+rx*math.sin(a),y,z,ry*math.cos(a),rz*math.cos(a))
              for a in np.linspace(-math.pi/2,math.pi/2,12)],mat,18)
    # Tail tapers into a narrow blade. The shoulder rises into the neck.
    spine=[(-3.32,.18,0,.008),(-3,.10,0,.055),(-2.52,.03,0,.09),
           (-2,-.05,0,.13),(-1.54,-.09,0,.17),(-1.15,-.06,0,.25),
           (-.79,0,0,.34),(-.45,.02,0,.39),(-.1,.02,0,.42),
           (.21,.05,0,.45),(.47,.10,0,.39),(.66,.15,0,.315),
           (.91,.22,0,.255),(1.20,.26,0,.246),(1.45,.23,0,.14)]
    # Extra rings keep the tight sleeping tail bend smooth.
    curve=[]
    for a,b in zip(spine[:5],spine[1:6]):
        curve.extend(tuple(np.array(a)*(1-t)+np.array(b)*t) for t in np.arange(0,1,.125))
    loft(curve+spine[5:],0,26)
    for i,(x,y,z,r) in enumerate(spine[2:-1]):
        h=r*(.47 if i<6 else .72)
        loft([(x,y+r*.79,0,r*.30,r*.28),(x-.05,y+r,0,r*.28,r*.16),
              (x-h,y+r+h*.80,0,.005)],2,9)
    for x in np.arange(-.65,.55,.145):
        oval(x,-.295+.11*x*x,0,.135,.122,.26,6)
    # Brow, muzzle and hinged jaw
    part=5
    loft([(1.,.29,0,.08),(1.19,.31,0,.30,.32),(1.40,.31,0,.36,.40),
          (1.59,.29,0,.315,.36),(1.78,.25,0,.215,.288),(2.06,.21,0,.16,.233),
          (2.19,.18,0,.12,.17),(2.22,.17,0,.02,.10)],0,28)
    part=2
    loft([(1.36,.11,0,.085,.27),(1.65,.056,0,.109,.30),(1.95,.039,0,.08,.214),
          (2.15,.052,0,.052,.164),(2.19,.08,0,.012,.09)],1)
    oval(1.84,.112,0,.29,.031,.18,8)
    part=0
    for side in (-1,1):
        s=side
        part=5
        oval(1.682,.348,s*.317,.121,.102,.060,4)
        oval(1.715,.35,s*.366,.029,.083,.019,5)
        oval(1.75,.383,s*.375,.021,.024,.01,9)
        oval(2.067,.288,s*.171,.059,.028,.05,5)
        loft([(1.24,.54,s*.20,.09),(1.45,.515,s*.324,.106),
              (1.66,.456,s*.332,.065),(1.85,.363,s*.26,.016)],2)
        for i in range(3):
            x,y,z=1.36-.034*i,.51-.17*i,s*(.228+.06*i)
            loft([(x,y,z,.13),(x-.20,y+.063,z+s*.13,.109),
                  (x-.43,y+.16-.05*i,z+s*.241,.055),
                  (x-.72+.075*i,y+.31-.09*i,z+s*.26,.003)],2)
        part=6
        for i in range(4):
            x=1.76+i*.094
            loft([(x,.134,s*(.255-.021*i),.028),(x-.012,.048,s*(.25-.021*i),.002)],7,7)
        # Haunches, elbows, forepaws and talons
        for hind in [True,False]:
            part=3 if hind else 4
            x=-.69 if hind else .40
            z=s*(.26 if hind else .32)
            oval(x,-.123,z,.29 if hind else .19,.264,.151)
            loft([(x,-.11,z,.16),(x+.13,-.28,z+s*.05,.134),
                  (x-.12,-.39,z+s*.09,.094),(x-.34,-.41,z+s*.06,.071)],1)
            for d in (-1,0,1):
                b=z+s*.07+d*.058
                loft([(x-.27,-.41,b,.055),(x-.43,-.43,b,.041),(x-.51,-.412,b,.01)],1,9)
                loft([(x-.43,-.44,b,.035),(x-.54,-.394,b,.003)],7,8)
        part=0
        loft([(-2.62,.06,0,.036),(-2.9,.12,s*.13,.046),
              (-3.18,.19,s*.21,.02),(-3.39,.24,s*.28,.001)],3)
        # Membranes between curved wing fingers, scalloped trailing edges
        part=1
        root=np.array([.40,.245,s*.24])
        wrist=np.array([.56,.72,s*1.67])
        ends=np.array([[-.76,.43,3.34],[-1.27,.30,2.68],[-1.52,.23,1.89],
                       [-1.51,.14,1.11],[-1.17,.035,.18],[.4,.245,.24]])*[1,1,s]
        def point(t,i):
            return wrist*(1-t)+ends[i]*t+np.array([.18,.15,s*.10])*math.sin(math.pi*t)
        for i in range(5):
            surface=[]
            for t in np.linspace(.001,1,16):
                row=[]
                for u in np.linspace(0,1,12):
                    v=t-.108*math.sin(math.pi*u)*t**3
                    P=(1-u)*point(v,i)+u*point(v,i+1)
                    P[1]-=.106*math.sin(math.pi*u)*v**.72
                    row.append(P)
                surface.append(row)
            grid(np.array(surface),3,False)
        for i in range(6):
            loft([(*point(t,i),(.062 if i in (0,5) else .035)*(1-.94*t)) for t in np.linspace(0,1,18)],2,9)
        loft([(*root,.148),(.13,.49,s*.91,.099),(*wrist,.082),(.74,.84,s*1.84,.003)],0)
        part=0
    return np.array(vertices,'f4'),np.array(faces,'u4')
