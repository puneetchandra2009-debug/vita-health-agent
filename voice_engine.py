from groq import Groq

def transcribe_voice_groq(api_key, audio_bytes, language_label="English"):
    """
    Converts recorded microphone voice notes into text using Speech-to-Text (STT)
    in English, Hindi, or Telugu.
    """
    client = Groq(api_key=api_key)

    lang_map = {
        "English": "en",
        "Hindi (हिंदी)": "hi",
        "Telugu (తెలుగు)": "te"
    }
    iso_lang = lang_map.get(language_label, "en")

    models_to_try = ["whisper-large-v3-turbo", "whisper-large-v3"]
    last_error = ""

    for model_name in models_to_try:
        try:
            transcription = client.audio.transcriptions.create(
                file=("recorded_voice.wav", audio_bytes),
                model=model_name,
                language=iso_lang,
                response_format="text"
            )
            return str(transcription).strip()
        except Exception as e:
            last_error = str(e)

    return f"⚠️ Could not transcribe voice ({last_error}). Please type your note below."