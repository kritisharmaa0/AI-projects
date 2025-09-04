from tts import text_to_speech
from stt import speech_to_text
from sts import speech_to_speech

def main():
    while True:
        print("\n--- Speech Application ---")
        print("1. Text to Speech (TTS)")
        print("2. Speech to Text (STT)")
        print("3. Speech to Speech (STS)")
        print("4. Exit")
        choice = input("Select (1/2/3/4): ")

        if choice == '1':
            text = input("Enter text to speak: ")
            text_to_speech(text)
        elif choice == '2':
            speech_to_text()
        elif choice == '3':
            try:
                duration = int(input("Recording duration in seconds (default 5): ") or 5)
            except ValueError:
                duration = 5
            speech_to_speech(duration)
        elif choice == '4':
            break
        else:
            print("❗ Invalid choice. Try again.")

if __name__ == "__main__":
    main()