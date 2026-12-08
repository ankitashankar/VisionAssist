
import cv2

from member1 import detect_objects
from announcement import announce_objects

def main():

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Cannot open webcam")
        return

    print("VisionAssist started!")
    print("Press Q to stop.")

    try:
        while True:

            ret, frame = cap.read()

            if not ret:
                print("Camera frame not received")
                break

            # Detect objects
            detections, output_frame = detect_objects(frame)

            # Announce detected objects
            announce_objects(detections)

            # Display camera output
            cv2.imshow("VisionAssist", output_frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
