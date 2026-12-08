"""YOLO11n object detector."""
from ultralytics import YOLO
import cv2
from position import describe_position, describe_proximity
class ObjectDetector:
    def __init__(self,model_path="yolo11n.pt",confidence=0.40,near_ratio=0.18):
        self.model=YOLO(model_path)
        self.confidence=confidence
        self.near_ratio=near_ratio
    def detect(self,frame):
        h,w=frame.shape[:2]
        result=self.model.predict(frame,conf=self.confidence,verbose=False,device="cpu")[0]
        found=[]
        annotated=frame.copy()
        for item in result.boxes:
            score=float(item.conf[0])
            if score < self.confidence: continue
            x1,y1,x2,y2=map(int,item.xyxy[0].tolist())
            name=self.model.names[int(item.cls[0])]
            box=(x1,y1,x2,y2)
            pos=describe_position(box,w)
            proximity=describe_proximity(box,w,h,self.near_ratio)
            found.append({"name":name,"confidence":score,"box":box,"position":pos,"proximity":proximity})
            cv2.rectangle(annotated,(x1,y1),(x2,y2),(0,255,255),3)
            cv2.putText(annotated,f"{name.upper()} | {pos.upper()} | {proximity.upper()} {score:.0%}",(x1,max(25,y1-9)),cv2.FONT_HERSHEY_SIMPLEX,.65,(0,255,255),2)
        return found,annotated
