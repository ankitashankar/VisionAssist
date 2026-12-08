
import cv2
from ultralytics import YOLO

# Load YOLO model
model = YOLO("yolo11n.pt")

# Open webcam
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Cannot open webcam")
    exit()

print("VisionAssist object detection started!")
print("Press Q to close.")

while True:

    # Capture webcam frame
    ret, frame = cap.read()

    if not ret:
        print("Failed to capture frame")
        break

    # Detect objects
    results = model(frame, verbose=False)

    # Draw bounding boxes and labels
    annotated_frame = results[0].plot()

    # Display output
    cv2.imshow("VisionAssist - Object Detection", annotated_frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release webcam
cap.release()
cv2.destroyAllWindows()
