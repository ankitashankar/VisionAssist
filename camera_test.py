
import cv2
import time

print("Opening webcam...")

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("Camera failed to open")
    exit()

print("Camera opened!")

for i in range(10):
    ret, frame = cap.read()

    if ret:
        print(f"Frame {i+1}: Successfully captured")
        cv2.imshow("VisionAssist Camera Test", frame)
        cv2.waitKey(500)
    else:
        print("Frame capture failed")

cap.release()
cv2.destroyAllWindows()

print("Camera test completed!")
