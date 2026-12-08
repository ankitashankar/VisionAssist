
import pythoncom
import win32com.client


def speak(message):
    pythoncom.CoInitialize()

    try:
        speaker = win32com.client.Dispatch("SAPI.SpVoice")
        print("Speaking:", message)
        speaker.Speak(str(message))

    except Exception as e:
        print("Voice error:", e)

    finally:
        pythoncom.CoUninitialize()
