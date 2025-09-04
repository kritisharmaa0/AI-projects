import os
import re
import speech_recognition as sr
from pydantic import BaseModel, Field
from typing import List, Literal, Optional
from dotenv import load_dotenv
import google.generativeai as genai
from gtts import gTTS
import playsound
import tempfile

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

Difficulty = Literal["beginner", "intermediate", "advanced"]

class Mistake(BaseModel):
    original: str
    correction: str
    explanation: str
    type: Literal["grammar", "spelling", "vocabulary", "punctuation", "coherence"]

class EvalPayload(BaseModel):
    overall_level: Difficulty
    grammar_errors: int
    spelling_errors: int
    vocabulary_level: Literal["A1", "A2", "B1", "B2", "C1", "C2"]
    fluency_score_0to10: float
    mistake_examples: List[Mistake] = Field(default_factory=list, max_items=10)
    rationale_short: str

targets = {
    "beginner": "Use CEFR A1–A2 vocab; short, simple sentences; simple tenses.",
    "intermediate": "Use CEFR B1–B2 vocab; some complex clauses; varied sentence length.",
    "advanced": "Use CEFR C1–C2 vocab; nuanced phrasing; idioms; connectors.",
}

def speak_tts(text: str):
    print(f"BOT: {text}")
    tts = gTTS(text=text, lang="en")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
        tmp_name = fp.name
    try:
        tts.save(tmp_name)
        playsound.playsound(tmp_name)
    finally:
        os.remove(tmp_name)

def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)  
    return text.strip()

def listen_and_transcribe(retries=3, device_index=None) -> str:
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    recognizer.energy_threshold = 300  

    for attempt in range(retries):
        try:
            with sr.Microphone(device_index=device_index) as source:
                print(" Speak now...")
                recognizer.adjust_for_ambient_noise(source, duration=3)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
            text = recognizer.recognize_google(audio, language='en-US')
            print(f"You said: {text}")
            return text
        except sr.UnknownValueError:
            print("Could not understand audio. Please try again.")
        except sr.RequestError as e:
            print(f"Error from speech service: {e}")
            break
        except sr.WaitTimeoutError:
            print("No speech detected. Try speaking louder or closer to the microphone.")
    return ""

def generate_sentences(difficulty: Difficulty, topic: Optional[str] = None) -> List[str]:
    with open("sentences.txt", "r", encoding="utf-8") as f:
        base_prompt = f.read().strip()

    system_instr = (
        f"{base_prompt}\nAudience level: {difficulty.upper()}. {targets[difficulty]} "
        "Produce exactly 5 short standalone sentences. "
        "Do NOT include headings, lists, or descriptions. "
        "Each sentence should be concise, clear, and end with a period. "
        "Separate sentences with a newline character."
    )

    prompt = f"Topic: {topic}" if topic else "Generate practical everyday themed sentences."
    model = genai.GenerativeModel("gemini-2.0-flash")
    resp = model.generate_content([system_instr, prompt])
    text_output = resp.text.strip() if resp.text else ""

    sentences = [s.strip() for s in text_output.split("\n") if s.strip()]
    while len(sentences) < 5:
        sentences.append("...")  

    return sentences[:5]

def evaluate_user(original: str, user_text: str) -> Optional[EvalPayload]:
    with open("sentences.txt", "r", encoding="utf-8") as f:
        base_prompt = f.read().strip()

    system_instr = (
        f"{base_prompt}\nYou are a strict ESL evaluator. Compare the user's spoken sentence "
        "against the ORIGINAL sentence. ONLY provide corrections that fix grammar, spelling, or fluency errors. "
        "DO NOT change the original meaning or add extra words. "
        "overall_level MUST be one of 'beginner', 'intermediate', 'advanced'. "
        "Provide ONLY valid JSON with these exact fields:\n"
        "overall_level: one of 'beginner', 'intermediate', 'advanced',\n"
        "grammar_errors: integer,\n"
        "spelling_errors: integer,\n"
        "vocabulary_level: one of 'A1', 'A2', 'B1', 'B2', 'C1', 'C2',\n"
        "fluency_score_0to10: number,\n"
        "mistake_examples: list of objects, each with fields:\n"
        "  - original (string, must match the original sentence)\n"
        "  - correction (string, only fix errors, preserve meaning)\n"
        "  - explanation (string)\n"
        "  - type (one of 'grammar', 'spelling', 'vocabulary', 'punctuation', 'coherence')\n"
        "rationale_short: short string."
    )

    model = genai.GenerativeModel("gemini-2.0-flash")
    resp = model.generate_content([
        system_instr,
        f"ORIGINAL:\n{original}\n\nUSER:\n{user_text}"
    ])

    cleaned_json = re.sub(r"^(?:```json\s*|```)|```$", "", resp.text.strip(), flags=re.DOTALL).strip()

    try:
        return EvalPayload.model_validate_json(cleaned_json)
    except Exception as e:
        print("\nInvalid JSON from model, skipping evaluation.")
        print("---- MODEL RESPONSE ----")
        print(resp.text)
        print("---- CLEANED JSON ----")
        print(cleaned_json)
        print("---- ERROR ----")
        print(e)
        return None

def is_pass(evaluation: EvalPayload, original_sentence: str, user_text: str) -> bool:
    min_len = max(5, int(len(original_sentence) * 0.7))  
    if evaluation.fluency_score_0to10 >= 7 and evaluation.grammar_errors == 0:
        if len(user_text.strip()) >= min_len:
            return True
    return False

if __name__ == "__main__":
    
    print("Available microphones:")
    for idx, name in enumerate(sr.Microphone.list_microphone_names()):
        print(idx, name)
    
    mic_index = None  

    level_requirements = {"beginner": 3, "intermediate": 3, "advanced": 2}

    for current_level in ["beginner", "intermediate", "advanced"]:
        repetitions = level_requirements[current_level]
        sentences = generate_sentences(current_level, "Daily routine")

        speak_tts(f"Here are five short, simple sentences about daily routines, suitable for {current_level} ESL learners. Listen carefully.")

        for i, sentence in enumerate(sentences, 1):
            speak_tts(f"Sentence {i}: {sentence}")

        round_num = 1
        while round_num <= repetitions:
            speak_tts(f"Round {round_num} for {current_level} level. Repeat the sentences now.")
            all_passed = True

            for i, sentence in enumerate(sentences, 1):
                print(f"\nSentence {i}: {sentence}")
                user_text = listen_and_transcribe(device_index=mic_index)

                if not user_text:
                    all_passed = False
                    continue

                normalized_user = normalize_text(user_text)
                normalized_original = normalize_text(sentence)
                evaluation = evaluate_user(sentence, user_text)

                if evaluation:
                    if is_pass(evaluation, sentence, user_text):
                        speak_tts("Good job! That was correct.")
                    else:
                        all_passed = False
                        speak_tts(f"Correction: {evaluation.mistake_examples[0].correction if evaluation.mistake_examples else 'Please try again.'}")
                else:
                    all_passed = False

            if all_passed:
                speak_tts(f"Congratulations! You have completed {current_level} level successfully. You will move to the next level.")
                break
            else:
                round_num += 1
                if round_num <= repetitions:
                    speak_tts(f"Let's try again in round {round_num}.")
                else:
                    speak_tts(f"Maximum attempts reached for {current_level} level. You will continue to practice this level.")

    speak_tts("All levels completed. Great work!")
