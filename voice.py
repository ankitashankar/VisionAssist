import win32com.client
import time

speaker = win32com.client.Dispatch("SAPI.SpVoice")

def speak(message):
    print("Speaking:", message)
    speaker.Speak(message)
    time.sleep(0.3)