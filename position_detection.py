
import cv2
from ultralytics import YOLO

# Load pretrained model
model = YOLO("yolo11n.pt")

# Open webcam
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Cannot open webcam")
    exit()

while True:

    ret, frame = cap.read()

    if not ret:
        break

    # Get frame dimensions
    height, width, _ = frame.shape

    # Divide frame into three regions
    left_boundary = width // 3
    right_boundary = 2 * width // 3

    # Detect objects
    results = model(frame, verbose=False)

    # Draw region boundaries
    cv2.line(frame, (left_boundary, 0),
             (left_boundary, height), (255, 0, 0), 2)

    cv2.line(frame, (right_boundary, 0),
             (right_boundary, height), (255, 0, 0), 2)

    # Process each detected object
    for box in results[0].boxes:

        # Get bounding box coordinates
        x1, y1, x2, y2 = map(
            int, box.xyxy[0].tolist()
        )

        # Get object name
        class_id = int(box.cls[0])
        object_name = model.names[class_id]

        # Calculate object centre
        center_x = (x1 + x2) // 2

        # Identify position
        if center_x < left_boundary:
            position = "LEFT"

        elif center_x < right_boundary:
            position = "CENTRE"

        else:
            position = "RIGHT"

        # Draw bounding box
        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        # Display object and position
        label = object_name + " - " + position

        cv2.putText(
            frame,
            label,
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    # Show output
    cv2.imshow("VisionAssist - Position Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
