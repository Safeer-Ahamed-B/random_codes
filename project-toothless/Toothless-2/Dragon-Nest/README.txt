Dragon Nest for Toothless-2 on Windows

Quit all dragon previews and the assistant from the tray. Extract Dragon-Nest
directly inside Toothless-2 beside main.pyw. Keep the existing .venv in the
parent folder of Toothless-2. Double-click Apply.cmd.

Setup uses the existing Python environment. It installs ModernGL and its
glcontext dependency if missing (internet needed), then tests OpenGL 3.3
before applying the overlay. If the test fails, the previous overlay stays
in place. Run on the local Windows desktop with graphics drivers installed.

Mouse over the resting dragon to trigger a full-screen figure eight with a
360-degree roll in each lobe. A short glide happens after 18 seconds at rest.
Touch during a late glide queues the loop for the next takeoff. Voice events
do not launch the loop. The desktop remains clickable through the overlay.
The preview zooms in for a close look at the resting pose. The installed
dragon is 15% smaller than Dragon Aerial at the same depth.

Quit the preview via its tray menu before starting Start.cmd.
Preview.cmd previews the installed version again. Restore.cmd restores the
overlay from before the first Nest install. It leaves the small renderer
modules and Python packages in place. No voice data or settings are changed.

The new dragon is a procedural model in ui/nest/model.py. Its skinning,
shading and projection live in ui/nest/render.py. A transparent PyQt6
window displays the offscreen frames. The dragon uses your primary monitor's
available area, keeping clear of the taskbar. The new 3D silhouette and
resting pose differ from the previous 2D sprites.
