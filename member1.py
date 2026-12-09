
import cv2
from ultralytics import YOLO

# Load YOLO model
model = YOLO("yolo11n.pt")


def detect_objects(frame):

    detected_objects = []

    height, width, _ = frame.shape

    left_boundary = width // 3
    right_boundary = 2 * width // 3

    # Detect objects
    results = model(frame, verbose=False)

    for box in results[0].boxes:

        confidence = float(box.conf[0])

        if confidence < 0.40:
            continue

        x1, y1, x2, y2 = map(
            int, box.xyxy[0].tolist()
        )

        class_id = int(box.cls[0])
        object_name = model.names[class_id]

        center_x = (x1 + x2) // 2

        if center_x < left_boundary:
            position = "LEFT"

        elif center_x < right_boundary:
            position = "CENTRE"

        else:
            position = "RIGHT"

        # Store information for Member 2
        detected_objects.append({
            "name": object_name,
            "position": position,
            "confidence": confidence,
            "box": (x1, y1, x2, y2),
            "frame_h": height
        })

        # Draw bounding box
        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        label = f"{object_name} - {position}"

        cv2.putText(
            frame,
            label,
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    return detected_objects, frame


# Run independently for testing
def main():

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Cannot open webcam")
        return

    print("VisionAssist started!")

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        detected_objects, output_frame = detect_objects(frame)

        cv2.imshow("VisionAssist", output_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

