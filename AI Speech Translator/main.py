import speech_recognition as sr
from gtts import gTTS
from googletrans import Translator
import os
import playsound

recognizer = sr.Recognizer()
translator = Translator()

def recognize_speech():
    with sr.Microphone() as source:
        print(" Speak something...")
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)

    try:
        text = recognizer.recognize_google(audio)
        print(f" You said: {text}")
        return text
    except sr.UnknownValueError:
        print(" Could not understand audio")
    except sr.RequestError as e:
        print(f" Could not request results; {e}")
    return None

def translate_text(text, target_language):
    try:
        translated = translator.translate(text, dest=target_language)
        print(f" Translated ({target_language}): {translated.text}")
        return translated.text
    except Exception as e:
        print(f" Translation error: {e}")
        return None

def speak_text(text, language):
    try:
        tts = gTTS(text=text, lang=language)
        filename = "translated.mp3"
        tts.save(filename)
        playsound.playsound(filename)
        os.remove(filename)
    except Exception as e:
        print(f" TTS error: {e}")

def main():
    print(" Speech Translator")
    target_language = input("Enter target language code (e.g., 'fr' for French, 'hi' for Hindi): ").strip().lower()

    while True:
        print("\nSay something or type 'exit' to quit.")
        speech = recognize_speech()
        if not speech:
            continue
        if "exit" in speech.lower():
            print(" Exiting...")
            break

        translated_text = translate_text(speech, target_language)
        if translated_text:
            speak_text(translated_text, target_language)

if __name__ == "__main__":
    main()
