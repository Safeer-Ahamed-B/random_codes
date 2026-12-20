"""Render one frame before replacing the user's overlay."""
from ui.aerial.render import Renderer, attitude
r = Renderer()
frame = r.draw(.1, .35, 1., 0., attitude(.3, .1, .25), 1.)
if frame.isNull() or frame.pixelColor(192,192).alpha() == 0:
    raise RuntimeError("OpenGL produced no visible model. Overlay unchanged.")
print("3D test passed on", r.ctx.info['GL_RENDERER'])
