import speech_recognition as sr
import whisper
import sounddevice as sd
import soundfile as sf
import tempfile

recognizer = sr.Recognizer()

def listen_google(prompt=None, speak_func=None):
    if speak_func and prompt:
        speak_func(prompt)
    with sr.Microphone() as source:
        print(" Listening via Google...")
        audio = recognizer.listen(source)
    try:
        text = recognizer.recognize_google(audio)
        print(f" You said: {text}")
        return text
    except sr.UnknownValueError:
        if speak_func:
            speak_func("Sorry, I didn't catch that.")
    except sr.RequestError as e:
        if speak_func:
            speak_func("Speech recognition service error.")
    return ""

def listen_whisper(prompt=None, speak_func=None):
    if speak_func and prompt:
        speak_func(prompt)

    fs = 44100  
    seconds = 5  

    print(" Recording via Whisper...")
    audio = sd.rec(int(seconds * fs), samplerate=fs, channels=1)
    sd.wait()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        sf.write(f.name, audio, fs)
        model = whisper.load_model("base")
        result = model.transcribe(f.name)
        print(f" Whisper heard: {result['text']}")
        return result["text"]
