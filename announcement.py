
from voice import speak

last_announced = set()

def announce_objects(detections):

    for obj in detections:

        name = obj["name"]
        position = obj["position"].lower()
        confidence = obj["confidence"]

        if confidence < 0.40:
            continue

        key = (name, position)

        if key not in last_announced:

            message = f"{name} detected on the {position}"

            print(message)
            speak(message)

            last_announced.add(key)
