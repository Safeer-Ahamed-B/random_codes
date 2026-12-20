"""Indexed geometry with articulated vertex skinning and depth-tested rendering."""
import sys, math
import numpy as np
import moderngl as gl
from PyQt6.QtGui import QImage
from .model import build

VS="""#version 330
in vec3 pos;
in float material;
in float bone;
uniform mat3 attitude;
uniform float time, beat, air, jaw, zoom;
out vec3 world, local;
flat out int mat;
vec2 turn(vec2 v,float a){
    return mat2(cos(a),sin(a),-sin(a),cos(a))*v;
}
void main(){
    vec3 p=pos;
    mat=int(material);
    local=pos;
    float rest=1.-air;
    float breath=.021*sin(1.88*time)*rest;
    float asleep=1.-smoothstep(.02,.44,air);
    if(bone==1.){
        float d=abs(p.z)-.24;
        float side=sign(p.z);
        float distal=smoothstep(.95,3.1,d);
        float a=.34+.82*sin(beat-.67*distal)*smoothstep(.92,1.,air);
        vec2 yz=turn(vec2(d,p.y-.245),a);
        vec3 open=vec3(p.x-.19*distal*cos(beat),yz.y+.245,side*(yz.x+.24));
        // Mantle over the haunches with the wrist tucked beside the neck.
        vec3 folded=vec3(.84*p.x-.354*d+.16,
                         .16+(p.y-.245)*.9+.065*d-.275*max(0.,d-1.9)+breath,
                         side*(.34+.19*sin(d)+.045*p.x));
        p=mix(folded,open,smoothstep(.52,1.,air));
    }else if(bone==2. || bone==5. || bone==6.){
        if(bone==2.)p.xy=turn(p.xy-vec2(1.44,.11),-.36*jaw)+vec2(1.44,.11);
        if(mat==4 || mat==9 || (mat==5 && pos.x<1.9)){
            p.y=mix(p.y,.345+.09*(p.x-1.68)*(p.x-1.68),asleep*.91);
            p.z+=sign(p.z)*.013*asleep;
        }
        p.xy=turn(p.xy-vec2(1.4,.28),-.092*rest)+vec2(1.4,.28);
        p.y-=rest*.246;
        if(bone==6.)p.y+=.091*rest;
        if(bone==2.)p.y+=.033*rest;
        p.x-=rest*.19;
        p.z+=rest*.18;
    }else if(bone==3. || bone==4.){
        // Forelegs extend below the muzzle, rear ankles fold against the hips.
        float distal=1.-smoothstep(-.39,-.19,p.y);
        vec3 paw=p;
        if(bone==4.){
            paw.x+=distal*(.55+(.55-p.x)*1.94);
            paw.y=mix(p.y,-.315+(p.y+.41)*1.51,distal);
            paw.z+=.29*distal;
        }else{
            paw.x+=distal*(.10+(-.62-p.x)*1.3);
            paw.y=mix(p.y,-.355+(p.y+.41)*.82,distal);
            paw.z*=1.13;
        }
        p=mix(p,paw,rest);
    }else{
        float tail=max(0.,-p.x-1.);
        p.z+=air*.16*tail*sin(time*3.+p.x*1.7);
        p.y+=air*.083*tail*sin(time*4.+p.x*1.7);
        if(tail>0.){
            float arc=min(3.141593,tail*3.1);
            float extra=max(0.,tail-1.013);
            vec3 curled=vec3(-1.-.433*sin(arc)+extra*1.44+pos.z*sin(arc),
                             -.01-.36*smoothstep(0.,1.2,tail)+.75*pos.y,
                             .355*(1.-cos(arc))+.42*extra+pos.z*cos(arc));
            p=mix(p,curled,rest);
        }else{
            float neck=smoothstep(.48,1.32,pos.x);
            p.y-=neck*rest*.218;
            p.x-=neck*rest*.16;
            p.z+=neck*rest*.18;
            p.y+=breath*smoothstep(-.36,.3,pos.y);
        }
    }
    world=attitude*p;
    float w=1.-world.z*.048;
    gl_Position=vec4(world.xy*.231*zoom,-world.z*.14,w);
}
"""
FS="""#version 330
in vec3 world, local;
flat in int mat;
out vec4 color;
uniform float air,jaw;
void main(){
    vec3 N=normalize(cross(dFdx(world),dFdy(world)));
    if(N.z<0.)N=-N;
    vec3 L=normalize(vec3(.38,.92,.6));
    vec3 H=normalize(L+vec3(0.,0.,1.));
    vec3 base=vec3(.108,.135,.185);
    if(mat==1)base=vec3(.15,.174,.205);
    if(mat==2)base=vec3(.175,.20,.26);
    if(mat==3)base=mix(vec3(.16,.084,.105),vec3(.48,.224,.126),smoothstep(.18,3.4,abs(local.z)));
    if(mat==6)base=vec3(.32,.258,.213);
    if(mat==7)base=vec3(.78,.672,.477);
    float light=.52+.66*max(0.,dot(N,L));
    float rim=pow(1.-max(N.z,0.),2.);
    float spec=pow(max(dot(N,H),0.),24.);
    vec3 c=base*light+vec3(.25,.42,.57)*rim+vec3(.33,.32,.30)*spec;
    if(mat==3)c*=mix(vec3(.42,.52,.68),vec3(1.),air);
    if(mat==3)c+=vec3(.14,.042,.009)*(1.-abs(N.y))*air;
    if(mat==4)c=mix(vec3(.073,.087,.115),vec3(1.,.57,.036),smoothstep(.04,.55,air+jaw));
    if(mat==5)c=vec3(.019,.017,.024);
    if(mat==8)c=vec3(1.,.22,.02)*jaw;
    if(mat==9)c=vec3(air+jaw);
    color=vec4(c,1.);
}
"""
class Renderer:
    def __init__(self):
        self.ctx=c=gl.create_standalone_context(require=330,**({'backend':'egl'} if sys.platform.startswith('linux') else {}))
        self.program=c.program(vertex_shader=VS,fragment_shader=FS)
        v,i=build()
        self.mesh=c.vertex_array(self.program,[(c.buffer(v.tobytes()),'3f 1f 1f','pos','material','bone')],c.buffer(i.tobytes()))
        self.size=384
        self.frame=c.simple_framebuffer((self.size,self.size),components=4)
        c.enable(gl.DEPTH_TEST)
    def draw(self,t,beat,air,jaw,matrix,zoom):
        self.frame.use()
        self.frame.clear(0,0,0,0)
        for key,value in dict(time=t,beat=beat,air=air,jaw=jaw,zoom=zoom).items():
            self.program[key].value=float(value)
        self.program['attitude'].write(np.ascontiguousarray(matrix.T,dtype='f4').tobytes())
        self.mesh.render()
        pixels=self.frame.read(components=4)
        return QImage(pixels,self.size,self.size,QImage.Format.Format_RGBA8888).mirrored(False,True)

def attitude(yaw,pitch,roll):
    c,s=math.cos,math.sin
    y=np.array([[c(yaw),0,-s(yaw)],[0,1,0],[s(yaw),0,c(yaw)]])
    p=np.array([[c(pitch),-s(pitch),0],[s(pitch),c(pitch),0],[0,0,1]])
    r=np.array([[1,0,0],[0,c(roll),-s(roll)],[0,s(roll),c(roll)]])
    return y@p@r
