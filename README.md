# ripcode-annotate

A simple image annotation library and desktop tool for learning data annotation with Python.

## Features

- Bounding box, polygon, point and keypoint annotation
- Image classification
- Semantic segmentation masks (from polygons and boxes)
- Visualization, editing, undo and saving
- Export to YOLO, COCO, Pascal VOC, mask PNG and CSV

## Installation

Requires Python 3.9 or newer.

```bash
pip install ripcode-annotate
```

The annotation window uses Tkinter. On Ubuntu/Debian, install it with `sudo apt install python3-tk` if it is missing.

## Quick start (GUI)

```bash
ripannotate gui my_images
```

`my_images` is a folder of `.jpg`, `.jpeg`, `.png`, `.bmp` or `.webp` files.

| Action | How |
|---|---|
| Bounding box | `b`, then drag |
| Polygon | `p`, click the corners, press `Enter` |
| Point | `o`, then click |
| Keypoints | `k`, click once to start the object, then click each keypoint (right-click to skip one) |
| Image class | `c` |
| Select and edit | `v`, then drag a shape or corner |
| Rename / delete selected | `r` / `Delete` |
| Remove last polygon corner | right-click |
| Cancel | `Esc` |
| Show filled masks | `m` |
| Undo / save | `u` / `s` |
| Previous / next image | `Left` / `Right` |

Work is saved automatically when you change image or close the window.

## Use as a library

```python
from ripcode_annotate import ImageAnnotator, export

a = ImageAnnotator("my_images/photo.jpg")  # loads saved annotations, if any
a.add_box("car", 50, 150, 250, 300)        # x1, y1, x2, y2 in pixels
a.add_polygon("road", [(10, 90), (60, 40), (110, 90)])
a.add_point("light", 80, 20)
a.add_keypoints("face", ["left_eye", "right_eye"], [(30, 30), None])  # None = not visible
a.set_class("street")
a.save()

a.draw(show_mask=True).save("preview.png")
export("my_images", "coco", "out_coco")
```

### API

| Name | Purpose |
|---|---|
| `add_box`, `add_polygon`, `add_point`, `add_keypoints` | Add a shape |
| `set_class(label)` | Set the image class |
| `relabel(index, label)`, `delete(index)`, `undo()` | Edit |
| `labels()`, `shapes` | Read annotations |
| `draw(show_mask=False)` | Preview as a Pillow image |
| `mask(classes)` | Segmentation mask as a Pillow image |
| `save()` | Write the annotation file |
| `export(folder, fmt, out)` | Export all saved annotations in a folder |

## Export

```bash
ripannotate export my_images yolo out_yolo
```

| Format | Output | Includes |
|---|---|---|
| `yolo` | labels, images, `data.yaml` | boxes, polygons (as boxes) |
| `yolo-seg` | same layout | polygons, boxes (as 4-point polygons) |
| `coco` | `annotations.json`, images | boxes, polygons, keypoints |
| `voc` | XML files, images | boxes, polygons (as boxes) |
| `mask` | mask PNGs, images, `classes.txt` | boxes, polygons |
| `csv` | `shapes.csv`, `classification.csv` | all shapes and image classes |

## Where data is stored

Annotations are saved in `my_images/annotations/`, one JSON file per image, with the class list in `classes.txt`.

## Limitations

- No brush tool for segmentation.
- In masks, background is 0 and classes start at 1, so the PNG looks almost black. Later shapes paint over earlier ones.
- YOLO `data.yaml` uses the same folder for training and validation. Split your data before real training.

## License

MIT
