import csv
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
from .core import ImageAnnotator, bounds, list_images, read_classes

FORMATS = ("yolo", "yolo-seg", "coco", "voc", "mask", "csv")


def _load(folder):
    items = [ImageAnnotator(p) for p in list_images(folder)]
    items = [a for a in items if a.json_path.exists()]
    if not items:
        raise ValueError("no saved annotations in this folder")
    stems = [a.path.stem.lower() for a in items]
    if len(stems) != len(set(stems)):
        raise ValueError("two images have the same name with different extensions")
    classes = read_classes(folder)
    for a in items:
        classes += [n for n in dict.fromkeys(a.labels()) if n not in classes]
    return items, classes


def _copy_image(a, folder):
    folder.mkdir(parents=True, exist_ok=True)
    with Image.open(a.path) as im:
        rotated = im.getexif().get(274, 1) != 1
    if rotated:
        a.image.save(folder / a.path.name)
    else:
        shutil.copy2(a.path, folder / a.path.name)


def _yolo(items, classes, out, segment):
    (out / "labels/train").mkdir(parents=True, exist_ok=True)
    for a in items:
        lines = []
        for s in a.shapes:
            if s["type"] == "box" or (s["type"] == "polygon" and not segment):
                x1, y1, x2, y2 = bounds(s["points"])
                if segment:
                    values = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
                else:
                    values = [((x1 + x2) / 2, (y1 + y2) / 2), (x2 - x1, y2 - y1)]
            elif s["type"] == "polygon":
                values = s["points"]
            else:
                continue
            nums = " ".join(f"{x / a.width:.6f} {y / a.height:.6f}" for x, y in values)
            lines.append(f"{classes.index(s['label'])} {nums}")
        (out / "labels/train" / (a.path.stem + ".txt")).write_text("\n".join(lines), encoding="utf-8")
        _copy_image(a, out / "images/train")
    names = "".join(f"  {i}: {json.dumps(n)}\n" for i, n in enumerate(classes))
    (out / "data.yaml").write_text(
        f"path: {json.dumps(out.resolve().as_posix())}\ntrain: images/train\n"
        f"val: images/train\nnames:\n{names}", encoding="utf-8")


def _coco(items, classes, out):
    cats = [{"id": i + 1, "name": n} for i, n in enumerate(classes)]
    images, anns = [], []
    for image_id, a in enumerate(items, 1):
        _copy_image(a, out / "images")
        images.append({"id": image_id, "file_name": a.path.name,
                       "width": a.width, "height": a.height})
        for s in a.shapes:
            kind = s["type"]
            if kind == "point":
                continue
            cid = classes.index(s["label"]) + 1
            pts = [p[:2] for p in s["points"] if len(p) < 3 or p[2]]
            x1, y1, x2, y2 = bounds(pts)
            w, h = x2 - x1, y2 - y1
            item = {"id": len(anns) + 1, "image_id": image_id, "category_id": cid,
                    "bbox": [x1, y1, w, h], "area": w * h, "iscrowd": 0, "segmentation": []}
            if kind == "polygon":
                item["segmentation"] = [[v for p in pts for v in p]]
                item["area"] = abs(sum(p[0] * q[1] - q[0] * p[1]
                                       for p, q in zip(pts, pts[1:] + pts[:1]))) / 2
            elif kind == "keypoints":
                cat = cats[cid - 1]
                if cat.setdefault("keypoints", s["names"]) != s["names"]:
                    raise ValueError(f"'{s['label']}' has different keypoint names")
                cat.setdefault("skeleton", [])
                item["keypoints"] = [v for p in s["points"] for v in p]
                item["num_keypoints"] = len(pts)
            anns.append(item)
    data = {"images": images, "annotations": anns, "categories": cats}
    (out / "annotations.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def _voc(items, out):
    (out / "Annotations").mkdir(parents=True, exist_ok=True)
    for a in items:
        _copy_image(a, out / "JPEGImages")
        root = ET.Element("annotation")
        ET.SubElement(root, "filename").text = a.path.name
        size = ET.SubElement(root, "size")
        for tag, v in (("width", a.width), ("height", a.height), ("depth", 3)):
            ET.SubElement(size, tag).text = str(v)
        for s in a.shapes:
            if s["type"] not in ("box", "polygon"):
                continue
            obj = ET.SubElement(root, "object")
            ET.SubElement(obj, "name").text = s["label"]
            box = ET.SubElement(obj, "bndbox")
            for tag, v in zip(("xmin", "ymin", "xmax", "ymax"), bounds(s["points"])):
                ET.SubElement(box, tag).text = str(round(v))
        ET.ElementTree(root).write(out / "Annotations" / (a.path.stem + ".xml"), encoding="utf-8")


def _mask(items, classes, out):
    (out / "masks").mkdir(parents=True, exist_ok=True)
    for a in items:
        _copy_image(a, out / "images")
        a.mask(classes).save(out / "masks" / (a.path.stem + ".png"))
    (out / "classes.txt").write_text("\n".join(["background"] + classes), encoding="utf-8")


def _csv(items, out):
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "classification.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "class"])
        w.writerows([a.path.name, a.label] for a in items if a.label)
    with open(out / "shapes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "type", "label", "name", "x", "y", "visibility"])
        for a in items:
            for s in a.shapes:
                names = s.get("names") or [""] * len(s["points"])
                for name, p in zip(names, s["points"]):
                    w.writerow([a.path.name, s["type"], s["label"], name, *p])


def export(folder, fmt, out):
    """Export all saved annotations of a folder. Returns the output path."""
    if fmt not in FORMATS:
        raise ValueError("format must be one of: " + ", ".join(FORMATS))
    items, classes = _load(folder)
    out = Path(out)
    if out.resolve() == Path(folder).resolve():
        raise ValueError("choose a different output folder")
    out.mkdir(parents=True, exist_ok=True)
    if fmt.startswith("yolo"):
        _yolo(items, classes, out, fmt == "yolo-seg")
    elif fmt == "coco":
        _coco(items, classes, out)
    elif fmt == "voc":
        _voc(items, out)
    elif fmt == "mask":
        _mask(items, classes, out)
    else:
        _csv(items, out)
    return out
