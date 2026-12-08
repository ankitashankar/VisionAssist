
from ultralytics import YOLO

# Load pretrained YOLO11n model
model = YOLO("yolo11n.pt")

print("YOLO model loaded successfully!")
print("Available objects:", model.names)
