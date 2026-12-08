"""VisionAssist keyboard-first Tkinter desktop application."""
import time, tkinter as tk
import cv2, numpy as np, sounddevice as sd
from PIL import Image, ImageTk
from camera import Camera
from detector import ObjectDetector
from speech import SpeechService
from config import load_settings, save_settings

PRIORITY={"person":0,"car":1,"motorcycle":1,"bus":1,"truck":1,"bicycle":1,"train":1,"boat":1}
class VisionAssistApp:
    def __init__(self,root):
        self.root=root; self.settings=load_settings()
        self.camera=Camera(self.settings["camera_index"]); self.detector=None
        self.speech=SpeechService(self.settings["speech_rate"],self.settings["speech_volume"])
        self.running=True; self.paused=False; self.last_spoken={}; self.latest_detections=[]
        self.latest_message="STARTING CAMERA"; self.find_mode=False
        self.find_items=["person","bottle","chair","cup","cell phone","book","laptop","backpack","umbrella","car"]
        self.find_index=0; self.target_object=None; self.dark_notified=False
        self._build_ui(); root.bind("<Key>",self._key_handler)
        root.protocol("WM_DELETE_WINDOW",self.quit); root.after(100,self._start)
    def _build_ui(self):
        self.root.title("VisionAssist"); self.root.configure(bg="black")
        self.root.geometry("1100x760"); self.root.minsize(850,620)
        tk.Label(self.root,text="VISIONASSIST",bg="black",fg="#FFFF00",font=("Arial",28,"bold")).pack(pady=(12,3))
        self.status=tk.Label(self.root,text="INITIALISING",bg="black",fg="#FFFF00",font=("Arial",19,"bold")); self.status.pack()
        self.latest=tk.Label(self.root,text=self.latest_message,bg="black",fg="#FFFF00",font=("Arial",31,"bold"),wraplength=1000,height=2); self.latest.pack(fill="x",padx=18,pady=8)
        self.video=tk.Label(self.root,bg="#111111",fg="#FFFF00",text="CAMERA STARTING",font=("Arial",24,"bold")); self.video.pack(fill="both",expand=True,padx=18,pady=10)
        tk.Label(self.root,text="SPACE Pause  |  R Repeat  |  S Summarise  |  F Find  |  M Mute  |  H Help  |  Q Quit",bg="black",fg="#FFFF00",font=("Arial",15,"bold"),wraplength=1000).pack(pady=14)
        self.root.focus_force()
    def _status(self,message):
        self.latest_message=message.upper(); self.latest.config(text=self.latest_message); self.speech.speak(message)
    def _start(self):
        self.status.config(text="LOADING YOLO11N")
        try:
            self.detector=ObjectDetector(confidence=self.settings["confidence"],near_ratio=self.settings["near_box_ratio"])
            if not self.camera.open():
                self.status.config(text="CAMERA DISCONNECTED"); self._status("Camera disconnected.")
                self.root.after(1600,self._start); return
            self.status.config(text="LIVE DETECTION"); self._status("Camera ready. VisionAssist is running."); self._tick()
        except Exception as exc:
            self.status.config(text=f"STARTUP ERROR: {exc}"); self._status("Unable to start object detection.")
    def _tick(self):
        if not self.running: return
        if not self.paused:
            ok,frame=self.camera.read()
            if not ok:
                self.status.config(text="CAMERA DISCONNECTED"); self._status("Camera disconnected.")
                self.camera.release(); self.root.after(1200,self._reconnect); return
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            too_dark=float(np.mean(gray))<24
            if too_dark and not self.dark_notified: self._status("It is too dark to detect objects clearly.")
            self.dark_notified=too_dark
            detections,annotated=self.detector.detect(frame); self.latest_detections=detections
            self._announce_detections(detections)
            rgb=cv2.cvtColor(annotated,cv2.COLOR_BGR2RGB); image=Image.fromarray(rgb); image.thumbnail((1000,480))
            photo=ImageTk.PhotoImage(image); self.video.configure(image=photo,text=""); self.video.image=photo
        self.root.after(30,self._tick)
    def _reconnect(self):
        if not self.running:return
        if self.camera.open():
            self.status.config(text="LIVE DETECTION"); self._status("Camera ready."); self._tick()
        else:self.root.after(1600,self._reconnect)
    def _announce_detections(self,detections):
        now=time.time(); items=sorted(detections,key=lambda d:PRIORITY.get(d["name"],2))
        if self.target_object: items=[d for d in items if d["name"]==self.target_object]
        for d in items:
            key=(d["name"],d["position"])
            if now-self.last_spoken.get(key,0)<self.settings["cooldown_seconds"]:continue
            self.last_spoken[key]=now
            if self.settings["verbosity"]=="brief": msg=f"{d['name']} {d['position']}."
            else: msg=f"{d['name']} detected on the {d['position']}, approximately {d['proximity']}."
            self.latest_message=msg.upper(); self.latest.config(text=self.latest_message)
            self.speech.speak(msg)
            if self.settings["beeps_enabled"]: self._beep(d["position"])
            break
    def _beep(self,position):
        freq={"left":440,"centre":660,"right":880}.get(position,660)
        try:
            rate=22050; t=np.arange(int(rate*.12))/rate
            sd.play((.12*np.sin(2*np.pi*freq*t)).astype(np.float32),rate,blocking=False)
        except Exception as exc: print("Beep unavailable:",exc)
    def _key_handler(self,event):
        key=event.keysym.lower()
        if self.find_mode:
            if key in ("left","right"):
                self.find_index=(self.find_index+(1 if key=="right" else -1))%len(self.find_items)
                self._status("Find object: "+self.find_items[self.find_index])
            elif key in ("return","enter"):
                self.target_object=self.find_items[self.find_index]; self.find_mode=False
                self._status("Finding "+self.target_object+". Press F to choose another.")
            elif key=="escape": self.find_mode=False; self.target_object=None; self._status("Find mode cancelled.")
            return
        if key=="space":
            self.paused=not self.paused; self.status.config(text="PAUSED" if self.paused else "LIVE DETECTION")
            self._status("Paused." if self.paused else "Resumed.")
        elif key=="r": self.speech.speak(self.latest_message.lower())
        elif key=="s":
            names=sorted({d["name"] for d in self.latest_detections})
            self.speech.speak("Surroundings: "+", ".join(names) if names else "No objects detected.")
        elif key=="f":
            self.find_mode=True; self.find_index=0
            self._status("Find mode. Use left and right arrows, Enter to select, Escape to cancel. "+self.find_items[0])
        elif key=="m":
            self.speech.muted=not self.speech.muted
            self.status.config(text="MUTED" if self.speech.muted else "LIVE DETECTION")
            if not self.speech.muted:self.speech.speak("Audio unmuted.")
        elif key=="h":self.speech.speak("Space pause or resume. R repeat. S summarise. F find. M mute. Q quit.")
        elif key=="q":self.quit()
    def quit(self):
        if not self.running:return
        self.running=False; save_settings(self.settings); self.camera.release(); self.speech.close(); self.root.destroy()
def main():
    root=tk.Tk(); VisionAssistApp(root); root.mainloop()
if __name__=="__main__":main()
