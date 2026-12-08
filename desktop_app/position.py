"""Image-relative position and rough proximity helpers."""
def describe_position(box, frame_width):
    x1, _, x2, _ = box
    center = (x1 + x2) / 2
    return "left" if center < frame_width/3 else "right" if center > frame_width*2/3 else "centre"
def describe_proximity(box, frame_width, frame_height, near_ratio=0.18):
    x1,y1,x2,y2=box
    ratio=max(0,x2-x1)*max(0,y2-y1)/max(1,frame_width*frame_height)
    return "near" if ratio >= near_ratio else "far"
