from position import get_position
from voice import speak

last_announced = {}

def announce_objects(detections, frame_width):
    for obj in detections:

        name = obj["name"]
        confidence = obj["confidence"]
        box = obj["box"]

        # Ignore low-confidence detections
        if confidence < 0.40:
            continue

        position = get_position(box, frame_width)

        key = (name, position)

        if key not in last_announced:
            message = f"{name} detected on the {position}"

            print(message)
            speak(message)

            last_announced[key] = True