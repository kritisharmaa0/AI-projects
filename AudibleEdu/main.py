import os
from dotenv import load_dotenv
import sttlanguage

load_dotenv()

TTS_ENGINE = os.getenv("TTS_ENGINE", "pyttsx3").lower()
STT_ENGINE = os.getenv("STT_ENGINE", "google").lower()

if TTS_ENGINE == "gtts":
    from ttslanguage import speak_gtts as speak
else:
    from ttslanguage import speak_pyttsx3 as speak

if STT_ENGINE == "whisper":
    listen = lambda prompt: sttlanguage.listen_whisper(prompt, speak_func=speak)
else:
    listen = lambda prompt: sttlanguage.listen_google(prompt, speak_func=speak)

def main():
    speak("Welcome! Say something after the beep.")
    result = listen("Please speak now.")
    speak(f"You said: {result}")

if __name__ == "__main__":
    main()
