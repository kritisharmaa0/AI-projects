import sounddevice as sd

def speech_to_speech(duration=5):
    print(f"🎤 Recording for {duration} seconds...")
    fs = 44100
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
    sd.wait()

    print("🔁 Playing your speech...")
    sd.play(recording, fs)
    sd.wait()