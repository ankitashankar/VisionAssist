"""Dedicated speech worker; engine is created and used inside that thread."""
import queue, threading, time
import pyttsx3
class SpeechService:
    def __init__(self,rate=175,volume=1.0):
        self.messages=queue.Queue(maxsize=1)
        self.rate=int(rate); self.volume=float(volume); self.muted=False
        self.stop_event=threading.Event()
        self.thread=threading.Thread(target=self._worker,daemon=True)
        self.thread.start()
    def _engine(self):
        e=pyttsx3.init(); e.setProperty("rate",self.rate); e.setProperty("volume",self.volume); return e
    def _worker(self):
        engine=None
        while not self.stop_event.is_set():
            try: msg=self.messages.get(timeout=.2)
            except queue.Empty: continue
            if msg is None: break
            if self.muted: continue
            try:
                if engine is None: engine=self._engine()
                engine.say(msg); engine.runAndWait()
            except Exception as exc:
                print("Speech engine restarting:",exc)
                try:
                    if engine: engine.stop()
                except Exception: pass
                engine=None; time.sleep(.2)
        try:
            if engine: engine.stop()
        except Exception: pass
    def speak(self,message,replace=True):
        if self.muted or not message: return
        if replace:
            while True:
                try: self.messages.get_nowait()
                except queue.Empty: break
        try: self.messages.put_nowait(str(message))
        except queue.Full: pass
    def update_voice(self,rate,volume):
        self.rate=int(rate); self.volume=float(volume)
    def close(self):
        self.stop_event.set()
        try: self.messages.put_nowait(None)
        except queue.Full: pass
