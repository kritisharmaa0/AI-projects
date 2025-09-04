import pyttsx3
from gtts import gTTS
import tempfile
import os
import platform

engine = pyttsx3.init()

def speak_pyttsx3(text):
    engine.say(text)
    engine.runAndWait()

def speak_gtts(text):
    tts = gTTS(text=text, lang='en')
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
        tts.save(fp.name)
        if platform.system() == "Windows":
            os.system(f"start {fp.name}")
        elif platform.system() == "Darwin":
            os.system(f"afplay {fp.name}")
        else:
            os.system(f"mpg123 {fp.name}")
