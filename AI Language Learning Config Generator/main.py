import json
import datetime
import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel(model_name="models/gemini-1.5-flash")  

def clean_topics(raw_topics):
    cleaned = []
    for t in raw_topics:
        t = t.lstrip("0123456789.-–• ").strip()
        cleaned.append(t)
    return cleaned

def get_dynamic_topics(target_language, difficulty_level):
    prompt = (
        f"Generate 5 relevant vocabulary learning topics in {target_language} "
        f"for a language learner at {difficulty_level} level. "
        f"Return ONLY the list of topics, one per line, without numbering or explanation."
    )
    try:
        response = model.generate_content(prompt)
        if response.text:
            topics = [line.strip() for line in response.text.split("\n") if line.strip()]
            return clean_topics(topics)
    except Exception as e:
        print(f" Gemini Error (topic generation): {e}")
    return ["General Topics"]

def translate_topics(topics, source_lang, target_lang):
    translated_pairs = []
    for topic in topics:
        try:
            prompt = (
                f"Translate this topic into {target_lang}: \"{topic}\". "
                f"Respond ONLY with the translation in {target_lang}, no English, no quotes, no explanations."
            )
            response = model.generate_content(prompt)
            translated_text = response.text.strip().strip('"')

            if translated_text.lower() == topic.lower():
                retry_prompt = (
                    f"Provide the {target_lang} translation ONLY for: \"{topic}\". "
                    f"No English, no extra words, no quotes."
                )
                retry_response = model.generate_content(retry_prompt)
                translated_text = retry_response.text.strip().strip('"')

            translated_pairs.append({
                "original": topic,
                "translated": translated_text
            })
        except Exception as e:
            print(f" Gemini Error (translation for '{topic}'): {e}")
            translated_pairs.append({
                "original": topic,
                "translated": "[translation failed]"
            })
    return translated_pairs

def generate_learning_json(target_language, known_language, difficulty_level, translated_topics):
    return {
        "metadata": {
            "target_language": target_language,
            "known_language": known_language,
            "difficulty_level": difficulty_level,
        },
        "lesson_plan": {
            "vocabulary": {
                "topics": [t["original"] for t in translated_topics],
                "translated_topics": translated_topics,
                "word_count": 10 if difficulty_level == "beginner" else 20,
                "include_examples": True,
                "translator": {
                    "enabled": True,
                    "default_provider": "gemini"
                }
            },
            "grammar": {
                "focus": "basic sentence structure" if difficulty_level == "beginner" else "complex tenses",
                "practice_type": "fill-in-the-blanks" if difficulty_level == "beginner" else "translation and composition"
            },
            "listening_practice": {
                "media_type": "audio",
                "duration_minutes": 5 if difficulty_level == "beginner" else 10
            },
            "speaking_practice": {
                "exercise_type": "repeat-after-me" if difficulty_level == "beginner" else "role-play scenario",
                "record_user_audio": True
            }
        },
        "tracking": {
            "completed": False,
            "user_notes": [],
            "last_accessed": str(datetime.datetime.now())
        }
    }

def main():
    print("\n AI Language Learning Config Generator")

    target_language = input(" Enter the target language (e.g., French): ").strip()
    known_language = input("  Enter your known language (e.g., English): ").strip()
    difficulty_level = input(" Enter difficulty level (beginner/intermediate/advanced): ").strip().lower()

    print("\n Choose topic source:")
    print("1 = Auto-generate with Gemini")
    print("2 = Manually enter topic(s)")
    choice = input("Select 1 or 2: ").strip()

    topics = []

    if choice == "1":
        print("\n Generating topics using Gemini...")
        topics = get_dynamic_topics(target_language, difficulty_level)
    elif choice == "2":
        raw = input("  Enter comma-separated topic(s) in the TARGET language (e.g., santé, nourriture): ")
        topics = [t.strip() for t in raw.split(",") if t.strip()]
    else:
        print(" Invalid choice. Exiting.")
        return

    print("\n Translating topics using Gemini...")
    translated = translate_topics(topics, target_language, known_language)

    print(" Generating JSON structure...")
    result_json = generate_learning_json(target_language, known_language, difficulty_level, translated)

    print("\n Final JSON Output:")
    print(json.dumps(result_json, indent=4, ensure_ascii=False))

    with open("learning_config.json", "w", encoding="utf-8") as f:
        json.dump(result_json, f, indent=4, ensure_ascii=False)
        print("\n File saved to learning_config.json")

if __name__ == "__main__":
    main()
