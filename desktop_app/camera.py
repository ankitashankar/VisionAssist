"""OpenCV webcam wrapper."""
import cv2
class Camera:
    def __init__(self,index=0):
        self.index=index
        self.capture=None
    def open(self):
        self.release()
        self.capture=cv2.VideoCapture(self.index,cv2.CAP_DSHOW)
        if not self.capture.isOpened():
            self.release()
            return False
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH,960)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT,540)
        return True
    def read(self):
        return (False,None) if self.capture is None else self.capture.read()
    def release(self):
        if self.capture is not None:
            self.capture.release()
            self.capture=None
