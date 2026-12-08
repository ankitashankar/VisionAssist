
from announcement import announce_objects

detections = [
    {
        "name": "person",
        "confidence": 0.92,
        "box": (50, 100, 200, 400)
    },
    {
        "name": "bottle",
        "confidence": 0.90,
        "box": (400, 100, 500, 300)
    }
]

announce_objects(detections, 640)
