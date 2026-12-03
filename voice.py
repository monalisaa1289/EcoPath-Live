"""Voice in and voice out.

* Speech to text: Google's free web speech endpoint via SpeechRecognition.
* Text to speech: gTTS.

Both need internet access and are best-effort: if they fail, the app
keeps working with text only.
"""

from __future__ import annotations

import io
from typing import Optional


def speak(text: str, lang: str) -> Optional[bytes]:
    """Return MP3 bytes for text, or None if TTS is unavailable."""
    try:
        from gtts import gTTS

        buf = io.BytesIO()
        gTTS(text=text, lang=lang).write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None


def transcribe(wav_bytes: bytes, locale: str) -> tuple[Optional[str], Optional[str]]:
    """Return (text, error). Exactly one of them is None."""
    try:
        import speech_recognition as sr
    except ImportError:
        return None, "Speech recognition library is not installed."

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language=locale), None
    except sr.UnknownValueError:
        return None, "Sorry, I could not understand that. Please try again or type it."
    except sr.RequestError as err:
        return None, f"Speech service unavailable ({err}). Please type instead."
    except Exception as err:  # bad audio format etc.
        return None, f"Could not process the recording ({type(err).__name__})."
