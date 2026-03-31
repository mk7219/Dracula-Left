# Dracula-Left 🧛‍♂️🖱️

A left-handed cursor theme based on [Dracula](https://draculatheme.com/).

Standard cursors point to the upper-left — optimized for right-handed users. **Dracula-Left** mirrors all asymmetric cursors (pointers, hands, pens) so the hotspot sits on the upper-right, making it natural for left-handed mouse users.

![Preview](preview.png)

## What's different?

All asymmetric cursors are horizontally flipped with adjusted hotspots:

- **Pointers/Arrows:** default, right_ptr, center_ptr, context-menu, help, progress
- **Hands:** pointer, openhand, dnd-move
- **Pens/Tools:** pencil, draft, color-picker
- **Drag & Drop:** alias, copy, dnd-no-drop, no-drop

Symmetric cursors (crosshair, resize handles, text cursor, etc.) remain unchanged.

## Install

### From release (ready to use)

```bash
# Copy the theme to your icons directory
mkdir -p ~/.local/share/icons/Dracula-Left
cp -r cursors index.theme ~/.local/share/icons/Dracula-Left/
```

Then go to **KDE System Settings → Appearance → Cursors** and select **Dracula-Left**.

### Build from source

If you want to rebuild the theme from an installed Dracula cursor theme:

```bash
pip install Pillow --break-system-packages
python3 build.py
```

This requires the original [Dracula cursor theme](https://draculatheme.com/gtk) to be installed.

## Requirements

- [Dracula cursor theme](https://draculatheme.com/gtk) (as source for building)
- Python 3 + [Pillow](https://pillow.readthedocs.io/) (only for rebuilding)
- KDE Plasma (or any X11/Wayland desktop that supports XCursor themes)

## Credits

- Original cursor theme by [Dracula Theme](https://github.com/dracula/gtk) contributors
- Flipping logic and build script by [Phi Studio One](https://github.com/mk7219)

## License

This project is licensed under the [GPL-3.0 License](LICENSE), same as the original Dracula GTK theme.
