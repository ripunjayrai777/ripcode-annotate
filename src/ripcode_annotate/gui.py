# import tkinter as tk
# from tkinter import filedialog, messagebox, simpledialog
# from PIL import Image, ImageDraw, ImageTk
# from .core import ImageAnnotator, bounds, list_images
# from .export import export, FORMATS

# MODES = {"b": "box", "p": "polygon", "o": "point", "k": "keypoints", "v": "select"}


# class App:
#     def __init__(self, root, folder):
#         self.root, self.folder = root, folder
#         self.files = list_images(folder)
#         if not self.files:
#             raise ValueError("no images found in " + str(folder))
#         self.index, self.mode, self.show_mask = 0, "box", False
#         self.templates, self.last_label = {}, ""
#         bar = tk.Frame(root)
#         bar.pack(fill="x")
#         buttons = [(f"{m.title()} ({k})", lambda m=m: self.set_mode(m)) for k, m in MODES.items()]
#         buttons += [("Class (c)", self.classify), ("Mask (m)", self.toggle_mask),
#                     ("Undo (u)", self.undo), ("Save (s)", self.save), ("Export", self.export),
#                     ("< Prev", lambda: self.go(-1)), ("Next >", lambda: self.go(1))]
#         for text, cmd in buttons:
#             tk.Button(bar, text=text, command=cmd).pack(side="left")
#         self.status = tk.Label(root, anchor="w")
#         self.status.pack(fill="x")
#         self.canvas = tk.Canvas(root, highlightthickness=0)
#         self.canvas.pack()
#         for event, fn in (("<ButtonPress-1>", self.press), ("<B1-Motion>", self.drag),
#                           ("<ButtonRelease-1>", self.release), ("<ButtonPress-3>", self.right)):
#             self.canvas.bind(event, fn)
#         keys = {"c": self.classify, "m": self.toggle_mask, "u": self.undo, "s": self.save,
#                 "r": self.relabel, "<Delete>": self.delete, "<Return>": self.finish_polygon,
#                 "<Escape>": self.cancel, "<Left>": lambda: self.go(-1),
#                 "<Right>": lambda: self.go(1)}
#         keys.update({k: (lambda m=m: self.set_mode(m)) for k, m in MODES.items()})
#         for key, fn in keys.items():
#             root.bind(key, lambda e, fn=fn: fn())
#         root.protocol("WM_DELETE_WINDOW", self.close)
#         self.open()

#     def open(self):
#         self.ann = ImageAnnotator(self.files[self.index])
#         self.scale = min(1, 1100 / self.ann.width, 650 / self.ann.height)
#         self.size = (max(1, int(self.ann.width * self.scale)), max(1, int(self.ann.height * self.scale)))
#         self.canvas.config(width=self.size[0], height=self.size[1])
#         self.cancel()

#     def cancel(self):
#         self.pending, self.kp, self.selected, self.start = [], None, None, None
#         self.refresh()

#     def refresh(self):
#         img = self.ann.draw(self.selected, self.show_mask)
#         if self.pending:
#             d = ImageDraw.Draw(img)
#             pts = [tuple(p) for p in self.pending if p]
#             if len(pts) > 1:
#                 d.line(pts, fill="yellow", width=max(2, self.ann.width // 400))
#             for x, y in pts:
#                 d.ellipse([x - 4, y - 4, x + 4, y + 4], fill="yellow")
#         self.photo = ImageTk.PhotoImage(img.resize(self.size, Image.LANCZOS))
#         self.canvas.delete("all")
#         self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
#         hint = f"  next keypoint: {self.kp[1][len(self.pending)]}" if self.kp else ""
#         self.status.config(text=f"{self.index + 1}/{len(self.files)}  {self.ann.path.name}"
#                                 f"  mode: {self.mode}{hint}")

#     def ask(self, prompt, initial=""):
#         value = simpledialog.askstring("ripcode-annotate", prompt, initialvalue=initial,
#                                        parent=self.root)
#         return (value or "").strip()

#     def ask_label(self):
#         label = self.ask("Label:", self.last_label)
#         self.last_label = label or self.last_label
#         return label

#     def set_mode(self, mode):
#         self.mode = mode
#         self.cancel()

#     def hit(self, x, y):
#         tol = 8 / self.scale
#         shapes = list(enumerate(self.ann.shapes))[::-1]
#         for i, s in shapes:
#             for j, p in enumerate(s["points"]):
#                 if (len(p) < 3 or p[2]) and abs(p[0] - x) <= tol and abs(p[1] - y) <= tol:
#                     return i, j
#         for i, s in shapes:
#             x1, y1, x2, y2 = bounds([p for p in s["points"] if len(p) < 3 or p[2]])
#             if x1 <= x <= x2 and y1 <= y <= y2:
#                 return i, None
#         return None, None

#     def press(self, e):
#         x, y = e.x / self.scale, e.y / self.scale
#         if self.mode == "box":
#             self.start = (e.x, e.y)
#         elif self.mode == "select":
#             self.selected, self.vertex = self.hit(x, y)
#             if self.selected is not None:
#                 self.start, self.moved = (x, y), False
#             self.refresh()
#         elif self.mode == "polygon":
#             self.pending.append(self.ann.clamp(x, y))
#             self.refresh()
#         elif self.mode == "point":
#             label = self.ask_label()
#             if label:
#                 self.ann.add_point(label, x, y)
#             self.refresh()
#         else:
#             self.keypoint(self.ann.clamp(x, y))

#     def keypoint(self, point):
#         if not self.kp:
#             label = self.ask_label()
#             if not label:
#                 return
#             names = self.templates.get(label) or next(
#                 (s["names"] for s in self.ann.shapes
#                  if s["label"] == label and s["type"] == "keypoints"), None)
#             if not names:
#                 text = self.ask("Keypoint names (comma separated):", "nose,left_eye,right_eye")
#                 names = [n.strip() for n in text.split(",") if n.strip()]
#             if not names:
#                 return
#             self.templates[label] = names
#             self.kp = (label, names)
#             self.refresh()
#             return  # first click only starts the object
#         self.pending.append(point)
#         if len(self.pending) == len(self.kp[1]):
#             if any(self.pending):
#                 self.ann.add_keypoints(*self.kp, self.pending)
#             self.pending, self.kp = [], None
#         self.refresh()

#     def right(self, e):
#         if self.mode == "keypoints" and self.kp:
#             self.keypoint(None)
#         elif self.pending:
#             self.pending.pop()
#             self.refresh()

#     def drag(self, e):
#         if self.start is None:
#             return
#         if self.mode == "box":
#             self.canvas.delete("temp")
#             self.canvas.create_rectangle(*self.start, e.x, e.y, outline="yellow", tags="temp")
#             return
#         x, y = e.x / self.scale, e.y / self.scale
#         if not self.moved:
#             self.ann.checkpoint()
#             self.moved = True
#         s = self.ann.shapes[self.selected]
#         pts = s["points"]
#         if self.vertex is not None:
#             pts[self.vertex][:2] = self.ann.clamp(x, y)
#         else:
#             vis = [p for p in pts if len(p) < 3 or p[2]]
#             x1, y1, x2, y2 = bounds(vis)
#             dx = max(-x1, min(x - self.start[0], self.ann.width - x2))
#             dy = max(-y1, min(y - self.start[1], self.ann.height - y2))
#             for p in vis:
#                 p[0], p[1] = p[0] + dx, p[1] + dy
#         self.start = (x, y)
#         self.refresh()

#     def release(self, e):
#         if self.start is None:
#             return
#         start, self.start = self.start, None
#         if self.mode == "box":
#             x1, y1, x2, y2 = (v / self.scale for v in (*start, e.x, e.y))
#             if abs(e.x - start[0]) > 3 and abs(e.y - start[1]) > 3:
#                 label = self.ask_label()
#                 if label:
#                     self.ann.add_box(label, x1, y1, x2, y2)
#         elif self.selected is not None and self.ann.shapes[self.selected]["type"] == "box":
#             s = self.ann.shapes[self.selected]
#             x1, y1, x2, y2 = bounds(s["points"])
#             s["points"] = [[x1, y1], [x2, y2]]
#         self.refresh()

#     def finish_polygon(self):
#         if self.mode == "polygon" and len(self.pending) >= 3:
#             label = self.ask_label()
#             if label:
#                 self.ann.add_polygon(label, self.pending)
#                 self.pending = []
#             self.refresh()

#     def delete(self):
#         if self.selected is not None:
#             self.ann.delete(self.selected)
#             self.cancel()

#     def relabel(self):
#         if self.selected is not None:
#             i = self.selected
#             self.ann.relabel(i, self.ask("New label:", self.ann.shapes[i]["label"]))
#             self.refresh()

#     def classify(self):
#         value = simpledialog.askstring("Classification", "Image class (blank removes):",
#                                        initialvalue=self.ann.label or "", parent=self.root)
#         if value is not None:
#             self.ann.set_class(value)
#             self.refresh()

#     def toggle_mask(self):
#         self.show_mask = not self.show_mask
#         self.refresh()

#     def undo(self):
#         self.ann.undo()
#         self.cancel()

#     def save(self):
#         self.ann.save()
#         self.status.config(text="Saved " + str(self.ann.json_path))

#     def autosave(self):
#         if self.ann.shapes or self.ann.label or self.ann.json_path.exists():
#             self.ann.save()

#     def go(self, step):
#         self.autosave()
#         self.index = (self.index + step) % len(self.files)
#         self.open()

#     def export(self):
#         self.autosave()
#         fmt = self.ask("Format: " + ", ".join(FORMATS), "yolo")
#         out = fmt and filedialog.askdirectory(title="Empty output folder", parent=self.root)
#         if out:
#             try:
#                 export(self.folder, fmt, out)
#                 messagebox.showinfo("Export", "Done: " + out)
#             except (ValueError, OSError) as err:
#                 messagebox.showerror("Export", str(err))

#     def close(self):
#         self.autosave()
#         self.root.destroy()


# def run(folder=None):
#     root = tk.Tk()
#     root.title("ripcode-annotate")
#     folder = folder or filedialog.askdirectory(title="Image folder")
#     if folder:
#         App(root, folder)
#         root.mainloop()


import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageDraw, ImageTk
from .core import ImageAnnotator, bounds, list_images
from .export import export, FORMATS

MODES = {"b": "box", "p": "polygon", "o": "point", "k": "keypoints", "v": "select"}
BAR, NORMAL, HOVER, ACTIVE, DONE = "#1f2430", "#343b4a", "#4a5368", "#2f80ed", "#27ae60"
HINTS = {"box": "Drag to draw a box", "polygon": "Click corners, Enter to finish",
         "point": "Click to place a point", "keypoints": "Click to start, then place each keypoint",
         "select": "Drag to move; r rename, Delete remove"}
CURSORS = {"box": "crosshair", "polygon": "crosshair", "point": "tcross",
           "keypoints": "tcross", "select": "hand2"}


class App:
    def __init__(self, root, folder):
        self.root, self.folder = root, folder
        self.files = list_images(folder)
        if not self.files:
            raise ValueError("no images found in " + str(folder))
        self.index, self.mode, self.show_mask = 0, "box", False
        self.templates, self.last_label = {}, ""
        bar = tk.Frame(root, bg=BAR, padx=4, pady=4)
        bar.pack(fill="x")
        self.buttons = {}
        groups = [
            [(m, f"{m.title()} ({k})", lambda m=m: self.set_mode(m)) for k, m in MODES.items()],
            [("class", "Class (c)", self.classify), ("mask", "Mask (m)", self.toggle_mask)],
            [("undo", "Undo (u)", self.undo), ("save", "Save (s)", self.save),
             ("export", "Export", self.export)],
            [("prev", "< Prev", lambda: self.go(-1)), ("next", "Next >", lambda: self.go(1))]]
        for group in groups:
            for name, text, cmd in group:
                b = tk.Button(bar, text=text, command=cmd, bg=NORMAL, fg="white",
                              activebackground=HOVER, activeforeground="white",
                              relief="flat", bd=0, padx=10, pady=5, cursor="hand2")
                b.pack(side="left", padx=2)
                b.bind("<Enter>", lambda e, n=name: self.paint(n, hover=True))
                b.bind("<Leave>", lambda e, n=name: self.paint(n))
                self.buttons[name] = b
            tk.Frame(bar, width=12, bg=BAR).pack(side="left")
        self.status = tk.Label(root, anchor="w")
        self.status.pack(fill="x")
        self.canvas = tk.Canvas(root, highlightthickness=0)
        self.canvas.pack()
        for event, fn in (("<ButtonPress-1>", self.press), ("<B1-Motion>", self.drag),
                          ("<ButtonRelease-1>", self.release), ("<ButtonPress-3>", self.right)):
            self.canvas.bind(event, fn)
        keys = {"c": self.classify, "m": self.toggle_mask, "u": self.undo, "s": self.save,
                "r": self.relabel, "<Delete>": self.delete, "<Return>": self.finish_polygon,
                "<Escape>": self.cancel, "<Left>": lambda: self.go(-1),
                "<Right>": lambda: self.go(1)}
        keys.update({k: (lambda m=m: self.set_mode(m)) for k, m in MODES.items()})
        for key, fn in keys.items():
            root.bind(key, lambda e, fn=fn: fn())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.open()

    def paint(self, name, hover=False):
        on = name == self.mode or (name == "mask" and self.show_mask)
        color = ACTIVE if on else HOVER if hover else NORMAL
        self.buttons[name].config(bg=color, activebackground=ACTIVE if on else HOVER)

    def highlight(self):
        for name in self.buttons:
            self.paint(name)
        self.canvas.config(cursor=CURSORS[self.mode])

    def open(self):
        self.ann = ImageAnnotator(self.files[self.index])
        self.scale = min(1, 1100 / self.ann.width, 650 / self.ann.height)
        self.size = (max(1, int(self.ann.width * self.scale)), max(1, int(self.ann.height * self.scale)))
        self.canvas.config(width=self.size[0], height=self.size[1])
        self.cancel()

    def cancel(self):
        self.pending, self.kp, self.selected, self.start = [], None, None, None
        self.refresh()

    def refresh(self):
        self.highlight()
        img = self.ann.draw(self.selected, self.show_mask)
        if self.pending:
            d = ImageDraw.Draw(img)
            pts = [tuple(p) for p in self.pending if p]
            if len(pts) > 1:
                d.line(pts, fill="yellow", width=max(2, self.ann.width // 400))
            for x, y in pts:
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill="yellow")
        self.photo = ImageTk.PhotoImage(img.resize(self.size, Image.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
        hint = f"  next keypoint: {self.kp[1][len(self.pending)]}" if self.kp else ""
        self.status.config(text=f"{self.index + 1}/{len(self.files)}  {self.ann.path.name}"
                                f"  |  {HINTS[self.mode]}{hint}")

    def ask(self, prompt, initial=""):
        value = simpledialog.askstring("ripcode-annotate", prompt, initialvalue=initial,
                                       parent=self.root)
        return (value or "").strip()

    def ask_label(self):
        label = self.ask("Label:", self.last_label)
        self.last_label = label or self.last_label
        return label

    def set_mode(self, mode):
        self.mode = mode
        self.cancel()

    def hit(self, x, y):
        tol = 8 / self.scale
        shapes = list(enumerate(self.ann.shapes))[::-1]
        for i, s in shapes:
            for j, p in enumerate(s["points"]):
                if (len(p) < 3 or p[2]) and abs(p[0] - x) <= tol and abs(p[1] - y) <= tol:
                    return i, j
        for i, s in shapes:
            x1, y1, x2, y2 = bounds([p for p in s["points"] if len(p) < 3 or p[2]])
            if x1 <= x <= x2 and y1 <= y <= y2:
                return i, None
        return None, None

    def press(self, e):
        x, y = e.x / self.scale, e.y / self.scale
        if self.mode == "box":
            self.start = (e.x, e.y)
        elif self.mode == "select":
            self.selected, self.vertex = self.hit(x, y)
            if self.selected is not None:
                self.start, self.moved = (x, y), False
            self.refresh()
        elif self.mode == "polygon":
            self.pending.append(self.ann.clamp(x, y))
            self.refresh()
        elif self.mode == "point":
            label = self.ask_label()
            if label:
                self.ann.add_point(label, x, y)
            self.refresh()
        else:
            self.keypoint(self.ann.clamp(x, y))

    def keypoint(self, point):
        if not self.kp:
            label = self.ask_label()
            if not label:
                return
            names = self.templates.get(label) or next(
                (s["names"] for s in self.ann.shapes
                 if s["label"] == label and s["type"] == "keypoints"), None)
            if not names:
                text = self.ask("Keypoint names (comma separated):", "nose,left_eye,right_eye")
                names = [n.strip() for n in text.split(",") if n.strip()]
            if not names:
                return
            self.templates[label] = names
            self.kp = (label, names)
            self.refresh()
            return  # first click only starts the object
        self.pending.append(point)
        if len(self.pending) == len(self.kp[1]):
            if any(self.pending):
                self.ann.add_keypoints(*self.kp, self.pending)
            self.pending, self.kp = [], None
        self.refresh()

    def right(self, e):
        if self.mode == "keypoints" and self.kp:
            self.keypoint(None)
        elif self.pending:
            self.pending.pop()
            self.refresh()

    def drag(self, e):
        if self.start is None:
            return
        if self.mode == "box":
            self.canvas.delete("temp")
            self.canvas.create_rectangle(*self.start, e.x, e.y, outline="yellow", tags="temp")
            return
        x, y = e.x / self.scale, e.y / self.scale
        if not self.moved:
            self.ann.checkpoint()
            self.moved = True
        s = self.ann.shapes[self.selected]
        pts = s["points"]
        if self.vertex is not None:
            pts[self.vertex][:2] = self.ann.clamp(x, y)
        else:
            vis = [p for p in pts if len(p) < 3 or p[2]]
            x1, y1, x2, y2 = bounds(vis)
            dx = max(-x1, min(x - self.start[0], self.ann.width - x2))
            dy = max(-y1, min(y - self.start[1], self.ann.height - y2))
            for p in vis:
                p[0], p[1] = p[0] + dx, p[1] + dy
        self.start = (x, y)
        self.refresh()

    def release(self, e):
        if self.start is None:
            return
        start, self.start = self.start, None
        if self.mode == "box":
            x1, y1, x2, y2 = (v / self.scale for v in (*start, e.x, e.y))
            if abs(e.x - start[0]) > 3 and abs(e.y - start[1]) > 3:
                label = self.ask_label()
                if label:
                    self.ann.add_box(label, x1, y1, x2, y2)
        elif self.selected is not None and self.ann.shapes[self.selected]["type"] == "box":
            s = self.ann.shapes[self.selected]
            x1, y1, x2, y2 = bounds(s["points"])
            s["points"] = [[x1, y1], [x2, y2]]
        self.refresh()

    def finish_polygon(self):
        if self.mode == "polygon" and len(self.pending) >= 3:
            label = self.ask_label()
            if label:
                self.ann.add_polygon(label, self.pending)
                self.pending = []
            self.refresh()

    def delete(self):
        if self.selected is not None:
            self.ann.delete(self.selected)
            self.cancel()

    def relabel(self):
        if self.selected is not None:
            i = self.selected
            self.ann.relabel(i, self.ask("New label:", self.ann.shapes[i]["label"]))
            self.refresh()

    def classify(self):
        value = simpledialog.askstring("Classification", "Image class (blank removes):",
                                       initialvalue=self.ann.label or "", parent=self.root)
        if value is not None:
            self.ann.set_class(value)
            self.refresh()

    def toggle_mask(self):
        self.show_mask = not self.show_mask
        self.refresh()

    def undo(self):
        self.ann.undo()
        self.cancel()

    def save(self):
        self.ann.save()
        self.status.config(text="Saved " + str(self.ann.json_path))
        self.buttons["save"].config(bg=DONE)
        self.root.after(800, lambda: self.paint("save"))

    def autosave(self):
        if self.ann.shapes or self.ann.label or self.ann.json_path.exists():
            self.ann.save()

    def go(self, step):
        self.autosave()
        self.index = (self.index + step) % len(self.files)
        self.open()

    def export(self):
        self.autosave()
        fmt = self.ask("Format: " + ", ".join(FORMATS), "yolo")
        out = fmt and filedialog.askdirectory(title="Empty output folder", parent=self.root)
        if out:
            try:
                export(self.folder, fmt, out)
                messagebox.showinfo("Export", "Done: " + out)
            except (ValueError, OSError) as err:
                messagebox.showerror("Export", str(err))

    def close(self):
        self.autosave()
        self.root.destroy()


def run(folder=None):
    root = tk.Tk()
    root.title("ripcode-annotate")
    folder = folder or filedialog.askdirectory(title="Image folder")
    if folder:
        App(root, folder)
        root.mainloop()
