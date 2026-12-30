# ripcode-annotate
Bounding box, polygon, semantic segmentation, classification, point and keypoint annotation.
Export: YOLO (detect/segment), COCO, Pascal VOC, masks, CSV.

    pip install ripcode-annotate
    ripannotate gui my_images/
    ripannotate export my_images/ coco out/

Keys: b box, p polygon, o point, k keypoints, v select/edit, c classify, m mask view,
u undo, s save, r relabel, Delete remove, Left/Right image, Enter finish polygon, Esc cancel.
Right click: remove last polygon vertex / skip a keypoint.

## Library use

    from ripcode_annotate import ImageAnnotator, export
    a = ImageAnnotator("my_images/cat.jpg")
    a.add_box("cat", 10, 10, 200, 180)
    a.add_polygon("ear", [(20, 20), (60, 20), (40, 60)])
    a.set_class("animal")
    a.save()
    a.draw().save("preview.png")
    export("my_images", "voc", "out_voc")

Notes: semantic masks are built from polygons and boxes (no brush); later shapes paint over
earlier ones; 0 is background. Single points are exported only by the csv format,
keypoint sets by coco and csv. YOLO data.yaml uses the same folder for train and val.
