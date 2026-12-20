OBSIDIAN   /   Toothless 2 desktop dragon

Quit Toothless in the tray. Place the whole Dragon-Upgrade folder directly under
Toothless-2. Apply.cmd should be beside patch.py and one level below main.pyw.
Double-click Apply.cmd, then press Enter to see the preview.

Move the cursor over the dragon to trigger takeoff and fire. Watch its eyes when
you approach. It rests, changes walking direction and lands in a different spot.
The overlay stays click-through. Right-click its tray icon for Fly, Breathe fire
and Quit preview. Exit preview before starting Toothless-2/Start.cmd.
Preview has no microphone. In full mode say "Toothless, breathe fire" using
your configured wake phrase. Voice recognition and successful actions use
the existing LISTENING and FIRING signals. CHECKING displays three amber lights.

Restore.cmd returns to your original overlay after you quit the app.
No reinstall or re-enrollment. The update changes only ui/dragon_overlay.py
and adds three files under ui/obsidian. The previous overlay remains in
ui/dragon_overlay.py.before-obsidian. Additional assets are inert on restore.

The resting pose uses the original supplied still, clipped with a vector mask.
Other poses are newly generated matching artwork. This is a 2D animated sprite.
The overlay targets your primary Windows screen and uses the existing PyQt6.
