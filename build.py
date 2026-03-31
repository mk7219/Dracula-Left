#!/usr/bin/env python3
"""
dracula-cursor-left-builder.py
==============================
Erstellt ein Linkshänder-Cursor-Theme aus einem installierten
Dracula Cursor Theme. Liest XCursor-Binärdateien direkt,
spiegelt asymmetrische Cursor horizontal und passt Hotspots an.

Voraussetzung: pip install Pillow --break-system-packages

Aufruf: python3 dracula-cursor-left-builder.py
"""

import struct
import os
import shutil
import io
from pathlib import Path
from PIL import Image

# ============================================================
# Konfiguration
# ============================================================
THEME_NAME = "Dracula-Left"
SOURCE_PATHS = [
    Path.home() / ".icons" / "Dracula-cursors",
    Path.home() / ".local" / "share" / "icons" / "Dracula-cursors",
    Path("/usr/share/icons/Dracula-cursors"),
    Path.home() / ".icons" / "Dracula",
    Path.home() / ".local" / "share" / "icons" / "Dracula",
]
OUTPUT_DIR = Path.home() / ".local" / "share" / "icons" / THEME_NAME

# Cursor die gespiegelt werden müssen (asymmetrisch)
# Nur die echten Dateien, keine Symlinks
FLIP_CURSORS = {
    # Zeiger/Pfeile
    "default",          # Standard-Pfeil (left_ptr zeigt hierhin)
    "right_ptr",        # Rechts-Pfeil → wird zum Links-Pfeil
    "center_ptr",       # Zentrierter Pfeil
    "context-menu",     # Pfeil + Menü
    "help",             # Pfeil + Fragezeichen
    "progress",         # Pfeil + Ladekreis (animiert)
    # Hände
    "pointer",          # Zeigefinger
    "openhand",         # Offene Hand
    "dnd-move",         # Drag & Drop (closedhand → symlink hierhin)
    # Stifte/Marker
    "pencil",           # Stift
    "draft",            # Entwurf-Stift
    "color-picker",     # Pipette
    # Drag & Drop Varianten
    "alias",            # Pfeil + Shortcut
    "copy",             # Pfeil + Plus (dnd-copy → symlink hierhin)
    "dnd-no-drop",      # Pfeil + Verboten
    "no-drop",          # Kein Drop
}

# ============================================================
# XCursor Format Reader/Writer
# ============================================================
# Spec: https://man.archlinux.org/man/Xcursor.3
#
# Header:
#   magic    (4 bytes) = "Xcur" (0x72756358)
#   header   (4 bytes) = header size in bytes
#   version  (4 bytes) = file version (1.0 = 0x00010000)
#   ntoc     (4 bytes) = number of ToC entries
#
# ToC Entry (12 bytes each):
#   type     (4 bytes) = chunk type (0xFFFD0002 = image)
#   subtype  (4 bytes) = nominal size
#   position (4 bytes) = byte offset in file
#
# Image Chunk:
#   header   (4 bytes) = chunk header size (36)
#   type     (4 bytes) = 0xFFFD0002
#   subtype  (4 bytes) = nominal size
#   version  (4 bytes) = 1
#   width    (4 bytes)
#   height   (4 bytes)
#   xhot     (4 bytes)
#   yhot     (4 bytes)
#   delay    (4 bytes) = ms delay for animation
#   pixels   (width * height * 4 bytes) = ARGB32

XCURSOR_MAGIC = 0x72756358
XCURSOR_IMAGE_TYPE = 0xFFFD0002


def read_xcursor(filepath):
    """Liest eine XCursor-Datei und gibt eine Liste von Image-Chunks zurück."""
    with open(filepath, "rb") as f:
        data = f.read()

    # Header lesen
    magic, header_size, version, ntoc = struct.unpack_from("<IIII", data, 0)
    if magic != XCURSOR_MAGIC:
        raise ValueError(f"Keine gültige XCursor-Datei: {filepath}")

    # ToC lesen
    images = []
    offset = header_size
    for i in range(ntoc):
        chunk_type, subtype, position = struct.unpack_from("<III", data, 16 + i * 12)

        if chunk_type != XCURSOR_IMAGE_TYPE:
            continue

        # Image Chunk Header lesen
        (chunk_header, ctype, csubtype, cversion,
         width, height, xhot, yhot, delay) = struct.unpack_from(
            "<IIIIIIIII", data, position
        )

        # Pixel-Daten lesen (ARGB32, 4 bytes pro Pixel)
        pixel_offset = position + chunk_header
        pixel_size = width * height * 4
        pixels = data[pixel_offset:pixel_offset + pixel_size]

        images.append({
            "subtype": subtype,  # nominal size
            "width": width,
            "height": height,
            "xhot": xhot,
            "yhot": yhot,
            "delay": delay,
            "pixels": pixels,
        })

    return images


def write_xcursor(filepath, images):
    """Schreibt eine Liste von Image-Chunks als XCursor-Datei."""
    ntoc = len(images)
    header_size = 16  # magic + header_size + version + ntoc
    toc_size = ntoc * 12

    # Positionen berechnen
    # Jeder Image-Chunk: 36 Bytes Header + width*height*4 Bytes Pixel
    positions = []
    current_pos = header_size + toc_size
    for img in images:
        positions.append(current_pos)
        chunk_size = 36 + img["width"] * img["height"] * 4
        current_pos += chunk_size

    # Header schreiben
    out = bytearray()
    out += struct.pack("<IIII", XCURSOR_MAGIC, header_size, 0x00010000, ntoc)

    # ToC schreiben
    for i, img in enumerate(images):
        out += struct.pack("<III", XCURSOR_IMAGE_TYPE, img["subtype"], positions[i])

    # Image Chunks schreiben
    for img in images:
        out += struct.pack(
            "<IIIIIIIII",
            36,  # chunk header size
            XCURSOR_IMAGE_TYPE,
            img["subtype"],
            1,  # version
            img["width"],
            img["height"],
            img["xhot"],
            img["yhot"],
            img["delay"],
        )
        out += img["pixels"]

    with open(filepath, "wb") as f:
        f.write(out)


def flip_image_horizontal(img_data):
    """Spiegelt die Pixel-Daten und den Hotspot horizontal."""
    width = img_data["width"]
    height = img_data["height"]
    pixels = img_data["pixels"]

    # ARGB32 Pixel-Daten als PIL Image laden
    # XCursor: ARGB in little-endian = BGRA in Byte-Reihenfolge
    pil_img = Image.frombytes("RGBA", (width, height), pixels, "raw", "BGRA")

    # Horizontal spiegeln
    pil_img = pil_img.transpose(Image.FLIP_LEFT_RIGHT)

    # Zurück in BGRA Byte-Reihenfolge
    flipped_pixels = pil_img.tobytes("raw", "BGRA")

    # Hotspot anpassen
    new_xhot = width - 1 - img_data["xhot"]

    return {
        "subtype": img_data["subtype"],
        "width": width,
        "height": height,
        "xhot": new_xhot,
        "yhot": img_data["yhot"],
        "delay": img_data["delay"],
        "pixels": flipped_pixels,
    }


def find_source_dir():
    """Findet das installierte Dracula Cursor Theme."""
    for path in SOURCE_PATHS:
        if (path / "cursors").is_dir():
            return path
    return None


def main():
    print("=== Dracula Cursor Left-Handed Builder ===")
    print()

    # Quelle finden
    source_dir = find_source_dir()
    if not source_dir:
        print("FEHLER: Dracula Cursor Theme nicht gefunden!")
        print("Gesucht in:")
        for p in SOURCE_PATHS:
            print(f"  {p}")
        return

    source_cursors = source_dir / "cursors"
    print(f"Quelle:  {source_dir}")
    print(f"Ziel:    {OUTPUT_DIR}")
    print()

    # Ausgabe vorbereiten
    output_cursors = OUTPUT_DIR / "cursors"
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    output_cursors.mkdir(parents=True)

    # Alle Dateien durchgehen
    flipped_count = 0
    copied_count = 0
    symlink_count = 0
    error_count = 0

    for entry in sorted(source_cursors.iterdir()):
        name = entry.name

        if entry.is_symlink():
            # Symlink kopieren
            target = os.readlink(entry)
            (output_cursors / name).symlink_to(target)
            symlink_count += 1
            continue

        if not entry.is_file():
            continue

        if name in FLIP_CURSORS:
            # Cursor spiegeln
            try:
                images = read_xcursor(entry)
                flipped_images = [flip_image_horizontal(img) for img in images]
                write_xcursor(output_cursors / name, flipped_images)
                flipped_count += 1
                print(f"  ✓ GESPIEGELT: {name} ({len(images)} Frames)")
            except Exception as e:
                # Fallback: Original kopieren
                shutil.copy2(entry, output_cursors / name)
                error_count += 1
                print(f"  ✗ FEHLER bei {name}: {e} → Original kopiert")
        else:
            # Symmetrischer Cursor → einfach kopieren
            shutil.copy2(entry, output_cursors / name)
            copied_count += 1

    # index.theme erstellen
    index_content = f"""[Icon Theme]
Name={THEME_NAME}
Comment=Dracula cursor theme for left-handed users
Inherits=Dracula-cursors
"""
    (OUTPUT_DIR / "index.theme").write_text(index_content)

    # preview.png kopieren falls vorhanden
    preview = source_dir / "preview.png"
    if preview.exists():
        shutil.copy2(preview, OUTPUT_DIR / "preview.png")

    print()
    print(f"  {flipped_count} Cursor gespiegelt")
    print(f"  {copied_count} Cursor unverändert kopiert")
    print(f"  {symlink_count} Symlinks kopiert")
    if error_count:
        print(f"  {error_count} Fehler (Originale kopiert)")
    print()
    print("=" * 48)
    print("FERTIG!")
    print()
    print(f"Theme installiert: {OUTPUT_DIR}")
    print()
    print("Nächster Schritt:")
    print("  KDE Systemeinstellungen → Erscheinungsbild → Cursors")
    print(f"  → '{THEME_NAME}' auswählen → Anwenden")
    print()
    print("Falls der Cursor nicht sofort wechselt:")
    print("  Ausloggen und wieder einloggen.")
    print("=" * 48)


if __name__ == "__main__":
    main()
