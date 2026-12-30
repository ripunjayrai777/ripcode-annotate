import json
from PIL import Image
from ripcode_annotate import ImageAnnotator, export, FORMATS


def make(tmp_path):
    Image.new("RGB", (100, 50)).save(tmp_path / "a.png")
    a = ImageAnnotator(tmp_path / "a.png")
    a.add_box("car", 120, 40, 10, -5)
    a.add_polygon("road", [(0, 45), (20, 45), (10, 30)])
    a.add_point("light", 5, 5)
    a.add_keypoints("face", ["nose", "eye"], [(50, 20), None])
    a.set_class("street")
    a.save()
    return a


def test_reload_and_undo(tmp_path):
    a = make(tmp_path)
    assert a.shapes[0]["points"] == [[10, 0], [100, 40]]
    b = ImageAnnotator(tmp_path / "a.png")
    assert b.shapes == a.shapes and b.label == "street"
    b.delete(0)
    b.undo()
    assert b.shapes == a.shapes


def test_all_exports(tmp_path):
    make(tmp_path)
    for fmt in FORMATS:
        export(tmp_path, fmt, tmp_path / fmt)
    coco = json.loads((tmp_path / "coco/annotations.json").read_text())
    assert len(coco["annotations"]) == 3
    assert (tmp_path / "yolo/labels/train/a.txt").read_text().startswith("0 0.550000 0.400000")
    assert Image.open(tmp_path / "mask/masks/a.png").getpixel((50, 10)) == 1
    assert (tmp_path / "voc/Annotations/a.xml").exists()
