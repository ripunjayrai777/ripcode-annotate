import copy
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
COLORS = [(230, 25, 75), (60, 180, 75), (0, 130, 200), (245, 130, 48),
          (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60)]


def list_images(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in EXTS)


def read_classes(folder):
    f = Path(folder) / "annotations" / "classes.txt"
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def bounds(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


class ImageAnnotator:
    """Annotations of one image, saved in <folder>/annotations/<image name>.json"""

    def __init__(self, image_path):
        self.path = Path(image_path)
        self.image = ImageOps.exif_transpose(Image.open(self.path)).convert("RGB")
        self.width, self.height = self.image.size
        self.json_path = self.path.parent / "annotations" / (self.path.name + ".json")
        self.shapes, self.label, self._history = [], None, []
        if self.json_path.exists():
            data = json.loads(self.json_path.read_text(encoding="utf-8"))
            self.shapes, self.label = data["shapes"], data.get("class")

    def checkpoint(self):
        self._history.append((copy.deepcopy(self.shapes), self.label))

    def undo(self):
        if self._history:
            self.shapes, self.label = self._history.pop()

    def clamp(self, x, y):
        return [round(float(max(0, min(x, self.width))), 2),
                round(float(max(0, min(y, self.height))), 2)]

    def _add(self, kind, label, points, **extra):
        label = label.strip()
        if not label:
            raise ValueError("label is empty")
        self.checkpoint()
        self.shapes.append({"type": kind, "label": label, "points": points, **extra})
        return self.shapes[-1]

    def add_box(self, label, x1, y1, x2, y2):
        x1, y1, x2, y2 = bounds([self.clamp(x1, y1), self.clamp(x2, y2)])
        if x1 == x2 or y1 == y2:
            raise ValueError("box has zero area")
        return self._add("box", label, [[x1, y1], [x2, y2]])

    def add_polygon(self, label, points):
        pts = [self.clamp(*p) for p in points]
        if len(pts) < 3:
            raise ValueError("polygon needs at least 3 points")
        return self._add("polygon", label, pts)

    def add_point(self, label, x, y):
        return self._add("point", label, [self.clamp(x, y)])

    def add_keypoints(self, label, names, points):
        """points: one (x, y) per name, or None if not visible"""
        if len(names) != len(points) or all(p is None for p in points):
            raise ValueError("give one point per name, at least one visible")
        pts = [[0, 0, 0] if p is None else self.clamp(*p) + [2] for p in points]
        return self._add("keypoints", label, pts, names=list(names))

    def set_class(self, label):
        self.checkpoint()
        self.label = label.strip() or None

    def delete(self, index):
        self.checkpoint()
        del self.shapes[index]

    def relabel(self, index, label):
        if label.strip():
            self.checkpoint()
            self.shapes[index]["label"] = label.strip()

    def labels(self):
        return [s["label"] for s in self.shapes]

    def save(self):
        folder = self.json_path.parent
        folder.mkdir(exist_ok=True)
        classes = read_classes(self.path.parent)
        for name in self.labels():
            if name not in classes:
                classes.append(name)
        (folder / "classes.txt").write_text("\n".join(classes), encoding="utf-8")
        data = {"image": self.path.name, "width": self.width, "height": self.height,
                "class": self.label, "shapes": self.shapes}
        self.json_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def mask(self, classes):
        """Semantic mask: pixel value = class index + 1, background = 0"""
        if len(classes) > 255:
            raise ValueError("mask supports at most 255 classes")
        out = Image.new("L", (self.width, self.height), 0)
        draw = ImageDraw.Draw(out)
        for s in self.shapes:
            value = classes.index(s["label"]) + 1
            if s["type"] == "polygon":
                draw.polygon([tuple(p) for p in s["points"]], fill=value)
            elif s["type"] == "box":
                draw.rectangle([tuple(p) for p in s["points"]], fill=value)
        return out

    def draw(self, selected=None, show_mask=False):
        out = self.image.copy()
        classes = read_classes(self.path.parent)
        classes += [n for n in dict.fromkeys(self.labels()) if n not in classes]
        color = lambda name: COLORS[classes.index(name) % len(COLORS)]
        d = ImageDraw.Draw(out, "RGBA")
        width = max(2, self.width // 400)
        r = width * 2
        for i, s in enumerate(self.shapes):
            c = (255, 255, 0) if i == selected else color(s["label"])
            pts = [tuple(p[:2]) for p in s["points"] if len(p) < 3 or p[2]]
            fill = c + (110,) if show_mask else None
            if s["type"] == "box":
                d.rectangle(pts, outline=c, width=width, fill=fill)
            elif s["type"] == "polygon":
                if fill:
                    d.polygon(pts, fill=fill)
                d.line(pts + pts[:1], fill=c, width=width)
            if s["type"] != "box" or i == selected:
                for x, y in pts:
                    d.ellipse([x - r, y - r, x + r, y + r], fill=c)
            x, y = bounds(pts)[:2]
            d.text((x + 4, y + 4), s["label"], fill=c)
        if self.label:
            d.text((8, 8), "class: " + self.label, fill=(255, 255, 0))
        return out
