import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, colorchooser, messagebox

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:
    raise SystemExit("Pillow is required. Run: py -m pip install Pillow")

SIZE = 256
PARTS = ("head", "torso", "left_arm", "right_arm", "left_leg", "right_leg", "extra")
DEFAULT_SCRIPT = '''"""Custom AVA behavior hooks.

A compatible AVA Python runtime can call on_update(character, world, dt)
once per update and on_ability(character, world, target) when used.
"""

def on_update(character, world, dt):
    # Example: slowly regenerate energy.
    character["energy"] = min(
        character.get("max_energy", 100),
        character.get("energy", 100) + 0.5 * dt,
    )

def on_ability(character, world, target):
    # Return a value your runtime understands.
    return {"type": "none"}
'''

class CharacterBuilder:
    def __init__(self, root):
        self.root = root
        root.title("AVA Python Character Builder")
        root.geometry("1120x760")
        root.minsize(900, 650)
        self.layers = {name: Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)) for name in PARTS}
        self.undo_stack = {name: [] for name in PARTS}
        self.part = tk.StringVar(value="head")
        self.color = "#222222"
        self.brush = tk.IntVar(value=8)
        self.eraser = tk.BooleanVar(value=False)
        self.name = tk.StringVar(value="My AVA")
        self.char_id = tk.StringVar(value="my_ava")
        self.hp = tk.IntVar(value=100)
        self.speed = tk.DoubleVar(value=3.0)
        self.script = DEFAULT_SCRIPT
        self.last_point = None
        self.canvas_image = None
        self.preview_image = None
        self._build()
        self._refresh_canvas()
        self._refresh_preview()

    def _build(self):
        root = ttk.Frame(self.root, padding=10)
        root.pack(fill="both", expand=True)
        left = ttk.Frame(root)
        left.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(root, width=350)
        right.pack(side="right", fill="y", padx=(14, 0))
        right.pack_propagate(False)

        ttk.Label(left, text="Draw character parts", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        bar = ttk.Frame(left)
        bar.pack(fill="x", pady=8)
        ttk.Label(bar, text="Layer").pack(side="left")
        chooser = ttk.Combobox(bar, textvariable=self.part, values=PARTS, state="readonly", width=13)
        chooser.pack(side="left", padx=5)
        chooser.bind("<<ComboboxSelected>>", lambda _e: self._refresh_canvas())
        ttk.Button(bar, text="Color", command=self._choose_color).pack(side="left", padx=3)
        ttk.Checkbutton(bar, text="Eraser", variable=self.eraser).pack(side="left", padx=4)
        ttk.Label(bar, text="Brush").pack(side="left", padx=(8, 2))
        ttk.Scale(bar, from_=1, to=32, variable=self.brush, orient="horizontal", length=100).pack(side="left")
        ttk.Button(bar, text="Undo", command=self._undo).pack(side="left", padx=4)
        ttk.Button(bar, text="Clear", command=self._clear).pack(side="left")

        self.canvas = tk.Canvas(left, width=SIZE, height=SIZE, bg="#eeeeee",
                                highlightthickness=1, highlightbackground="#777")
        self.canvas.pack(anchor="nw")
        self.canvas.bind("<ButtonPress-1>", self._start_stroke)
        self.canvas.bind("<B1-Motion>", self._continue_stroke)
        self.canvas.bind("<ButtonRelease-1>", lambda _e: setattr(self, "last_point", None))
        ttk.Label(left, text="Each layer exports as a separate transparent PNG.").pack(anchor="w", pady=8)

        ttk.Label(right, text="Character settings", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        self._field(right, "Name", self.name)
        self._field(right, "ID", self.char_id)
        self._field(right, "HP", self.hp)
        self._field(right, "Move speed", self.speed)
        ttk.Separator(right).pack(fill="x", pady=12)
        ttk.Label(right, text="Assembled preview", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.preview = ttk.Label(right)
        self.preview.pack(anchor="w", pady=5)
        ttk.Button(right, text="Refresh preview", command=self._refresh_preview).pack(anchor="w")
        ttk.Separator(right).pack(fill="x", pady=12)
        ttk.Label(right, text="Python behavior script", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        ttk.Label(right, text="Edit the actual .py file exported with your character.").pack(anchor="w", pady=4)
        ttk.Button(right, text="Open script editor", command=self._edit_script).pack(anchor="w")
        ttk.Button(right, text="Export character folder", command=self._export).pack(fill="x", pady=(16, 5))
        ttk.Button(right, text="Import character folder", command=self._import).pack(fill="x")
        ttk.Label(right, text="Python scripts are executable. Only run scripts you wrote or trust.",
                  foreground="#a33", wraplength=320).pack(anchor="w", pady=12)

    def _field(self, parent, label, variable):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=14).pack(side="left")
        ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True)

    def _choose_color(self):
        selected = colorchooser.askcolor(self.color, parent=self.root)[1]
        if selected:
            self.color = selected

    def _point(self, event):
        return max(0, min(SIZE - 1, event.x)), max(0, min(SIZE - 1, event.y))

    def _start_stroke(self, event):
        name = self.part.get()
        self.undo_stack[name].append(self.layers[name].copy())
        if len(self.undo_stack[name]) > 30:
            self.undo_stack[name].pop(0)
        self.last_point = self._point(event)
        self._paint(event)

    def _continue_stroke(self, event):
        self._paint(event)

    def _paint(self, event):
        name = self.part.get()
        point = self._point(event)
        image = self.layers[name]
        draw = ImageDraw.Draw(image)
        width = max(1, int(self.brush.get()))
        fill = (0, 0, 0, 0) if self.eraser.get() else (*bytes.fromhex(self.color[1:]), 255)
        x, y = point
        radius = width / 2
        if self.last_point is None:
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=fill)
        else:
            draw.line((*self.last_point, x, y), fill=fill, width=width)
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=fill)
        self.last_point = point
        self._refresh_canvas()
        self._refresh_preview()

    def _refresh_canvas(self):
        bg = Image.new("RGBA", (SIZE, SIZE), "#eeeeee")
        bg.alpha_composite(self.layers[self.part.get()])
        self.canvas_image = ImageTk.PhotoImage(bg)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.canvas_image)

    def _refresh_preview(self):
        preview = Image.new("RGBA", (260, 260), "#eeeeee")
        layout = {
            "head": (91, 10, 78, 78), "torso": (88, 86, 84, 105),
            "left_arm": (45, 92, 48, 92), "right_arm": (167, 92, 48, 92),
            "left_leg": (91, 174, 34, 72), "right_leg": (135, 174, 34, 72),
            "extra": (0, 0, 260, 260),
        }
        for name in PARTS:
            layer = self.layers[name]
            if layer.getbbox():
                x, y, w, h = layout[name]
                preview.alpha_composite(layer.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        self.preview_image = ImageTk.PhotoImage(preview)
        self.preview.configure(image=self.preview_image)

    def _undo(self):
        name = self.part.get()
        if self.undo_stack[name]:
            self.layers[name] = self.undo_stack[name].pop()
            self._refresh_canvas()
            self._refresh_preview()

    def _clear(self):
        name = self.part.get()
        self.undo_stack[name].append(self.layers[name].copy())
        self.layers[name] = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        self._refresh_canvas()
        self._refresh_preview()

    def _edit_script(self):
        window = tk.Toplevel(self.root)
        window.title("scripts/behavior.py")
        window.geometry("760x560")
        editor = tk.Text(window, wrap="none", font=("Consolas", 10), undo=True)
        editor.pack(fill="both", expand=True)
        editor.insert("1.0", self.script)
        footer = ttk.Frame(window, padding=8)
        footer.pack(fill="x")
        def save():
            self.script = editor.get("1.0", "end-1c")
            window.destroy()
        ttk.Button(footer, text="Save script", command=save).pack(side="right")

    def _safe_id(self):
        value = re.sub(r"[^a-zA-Z0-9_-]+", "_", self.char_id.get()).strip("_-").lower()
        return value or "my_ava"

    def _export(self):
        parent = filedialog.askdirectory(title="Choose where to create the character folder")
        if not parent:
            return
        char_id = self._safe_id()
        folder = Path(parent) / char_id
        try:
            (folder / "sprites" / "parts").mkdir(parents=True, exist_ok=True)
            (folder / "scripts").mkdir(exist_ok=True)
            parts = {}
            for name, image in self.layers.items():
                rel = f"sprites/parts/{name}.png"
                image.save(folder / rel)
                parts[name] = {"file": rel}
            data = {
                "format": "ava-python-character-v1",
                "name": self.name.get(),
                "id": char_id,
                "stats": {"hp": int(self.hp.get()), "move_speed": float(self.speed.get())},
                "parts": parts,
                "behavior_script": "scripts/behavior.py",
            }
            (folder / "character.json").write_text(json.dumps(data, indent=2) + "\\n", encoding="utf-8")
            (folder / "scripts" / "behavior.py").write_text(self.script.rstrip() + "\\n", encoding="utf-8")
            (folder / "README.txt").write_text(README, encoding="utf-8")
            messagebox.showinfo("Export complete", f"Created character folder:\\n{folder}", parent=self.root)
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc), parent=self.root)

    def _import(self):
        selected = filedialog.askdirectory(title="Select a character folder")
        if not selected:
            return
        folder = Path(selected)
        try:
            data = json.loads((folder / "character.json").read_text(encoding="utf-8"))
            self.name.set(data.get("name", "My AVA"))
            self.char_id.set(data.get("id", "my_ava"))
            stats = data.get("stats", {})
            self.hp.set(stats.get("hp", 100))
            self.speed.set(stats.get("move_speed", 3.0))
            for name, info in data.get("parts", {}).items():
                if name in self.layers:
                    path = folder / info["file"]
                    if path.is_file():
                        self.layers[name] = Image.open(path).convert("RGBA").resize((SIZE, SIZE))
            script_path = folder / data.get("behavior_script", "scripts/behavior.py")
            if script_path.is_file():
                self.script = script_path.read_text(encoding="utf-8")
            self._refresh_canvas()
            self._refresh_preview()
        except Exception as exc:
            messagebox.showerror("Import failed", str(exc), parent=self.root)

README = """AVA Python character pack

character.json: character metadata and sprite paths
sprites/parts/: transparent PNG body-part layers
scripts/behavior.py: custom Python behavior hooks

Expected hooks:
  on_update(character, world, dt)
  on_ability(character, world, target)

A compatible AVA runtime must load the metadata/assets and call these hooks.
This builder exports the character pack; it does not execute custom scripts
or include a full runtime. Python scripts are executable code: only run
scripts from sources you trust.
"""

if __name__ == "__main__":
    root = tk.Tk()
    CharacterBuilder(root)
    root.mainloop()
