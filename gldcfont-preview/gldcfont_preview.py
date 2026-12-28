#!/usr/bin/env python3
"""GLDC font viewer: browse a .c font array and display it as an image."""
import re
import tkinter as tk
from tkinter import filedialog

from PIL import Image, ImageDraw, ImageTk

CHAR_COUNT = 128
CHAR_WIDTH = 6
SCALE = 4


def parse_font(path):
    with open(path, encoding="utf-8") as f:
        source = f.read()
    return [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", source)]


def render(data, selected=None):
    cols = 16
    rows = (CHAR_COUNT + cols - 1) // cols
    cell_w = CHAR_WIDTH * SCALE + 8
    cell_h = 8 * SCALE + 20

    img = Image.new("RGB", (cols * cell_w, rows * cell_h), "#202020")
    draw = ImageDraw.Draw(img)

    for char in range(CHAR_COUNT):
        offset = char * CHAR_WIDTH
        if offset + CHAR_WIDTH > len(data):
            break

        gx = (char % cols) * cell_w
        gy = (char // cols) * cell_h

        if char == selected:
            draw.rectangle((gx, gy, gx + cell_w - 1, gy + cell_h - 1), outline="#FFA500", width=2)

        draw.text((gx + 2, gy), f"{char:02X}", fill="#999999")

        for x in range(5):
            byte = data[offset + x]
            for y in range(7):
                if byte & (1 << (6 - y)):
                    px = gx + 3 + x * SCALE
                    py = gy + 14 + y * SCALE
                    draw.rectangle(
                        (px, py, px + SCALE - 1, py + SCALE - 1),
                        fill="#FFFFFF",
                    )

    return img


def main():
    root = tk.Tk()
    root.title("GLDC font viewer")

    info = tk.StringVar(value="Open a C file to view its font array")
    selection = tk.StringVar(value="Click a glyph to see its hex bytes")
    label = tk.Label(root, background="#202020")
    photo = None  # keep reference or Tk garbage-collects it
    state = {"data": None, "selected": None, "path": None}

    def show():
        nonlocal photo
        data = state["data"]
        if data is None:
            return
        photo = ImageTk.PhotoImage(render(data, state["selected"]))
        label.configure(image=photo)

    def on_click(event):
        data = state["data"]
        if data is None:
            return
        cell_w = CHAR_WIDTH * SCALE + 8
        cell_h = 8 * SCALE + 20
        char = (event.y // cell_h) * 16 + event.x // cell_w
        offset = char * CHAR_WIDTH
        if char >= CHAR_COUNT or offset + CHAR_WIDTH > len(data):
            return
        state["selected"] = char
        show()
        bytes_str = " ".join(f"0x{b:02X}" for b in data[offset:offset + CHAR_WIDTH])
        printable = repr(chr(char)) if 32 <= char < 127 else ""
        selection.set(f"char {char:02X} ({char}) {printable}:  {bytes_str}")

    def open_file():
        path = filedialog.askopenfilename(
            title="Select font C file",
            filetypes=[("C files", "*.c *.h"), ("All files", "*.*")],
        )
        if not path:
            return
        data = parse_font(path)
        state.update(data=data, selected=None, path=path)
        show()
        remaining = max(0, len(data) - CHAR_COUNT * CHAR_WIDTH)
        info.set(
            f"{path}  |  total bytes: {len(data)}, "
            f"ASCII bytes: {CHAR_COUNT * CHAR_WIDTH}, custom: {remaining}"
        )
        selection.set("Click a glyph to see its hex bytes")
        root.title(f"GLDC font viewer - {path}")

    tk.Button(root, text="Open C file...", command=open_file).pack(pady=4)
    tk.Label(root, textvariable=info).pack(pady=2)
    tk.Label(root, textvariable=selection, font=("TkFixedFont",)).pack(pady=2)
    label.pack()
    label.bind("<Button-1>", on_click)
    root.mainloop()


if __name__ == "__main__":
    main()
