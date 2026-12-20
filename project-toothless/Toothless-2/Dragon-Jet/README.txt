Dragon Jet uses the original Glide art and landing. It accelerates forward
before climbing. Install directly over Leap or Glide. No uninstall needed.

DRAGON GLIDE   /   Toothless 2 overlay

Quit the current dragon from its system tray menu. Put the Dragon-Jet
folder directly inside Toothless-2 and open Apply.cmd. The preview uses
the existing virtual environment. Right-click its tray icon to fly, test
fire or quit. Quit preview before starting Toothless-2/Start.cmd.

The dragon rests lying down for 18 seconds, then flies to the opposite
edge. It climbs, glides, slows down, opens its wings to brake, settles on
its paws and curls up. Hover over the dragon to wake it and trigger fire.
In full mode the normal LISTENING and FIRING signals still work.
The first rest in the MP4 demonstration is shortened. The live overlay
is transparent. The example background isn't part of the desktop pet.

To disable automatic trips, set SLEEP_SECONDS = 0 in the installed
Toothless-2/ui/dragon_overlay.py. Restart the assistant after editing.

This patch updates only ui/dragon_overlay.py and ui/glide. It keeps
the overlay present on first install as dragon_overlay.py.before-jet.
To revert, quit the app, run Restore.cmd and restart the app.
