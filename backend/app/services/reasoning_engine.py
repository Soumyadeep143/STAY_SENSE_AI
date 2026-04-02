import os
from app.core.config import settings


def generate_reasoning(query, context, intent):
    """Use Gemini chat completions when configured, otherwise fallback."""

    if settings.GOOGLE_APPLICATION_CREDENTIALS:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS

    if settings.GOOGLE_API_KEY or settings.GOOGLE_APPLICATION_CREDENTIALS:
        try:
            try:
                import google.genai as genai
            except ImportError:
                from google import generativeai as genai

            if settings.GOOGLE_API_KEY:
                genai.configure(api_key=settings.GOOGLE_API_KEY)

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a travel intelligence assistant. "
                        "Summarize hotel search results, safety, and local context concisely."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Query: {query}\n"
                        f"Location: {intent.get('location')}\n"
                        f"Context: {context}\n"
                        f"Intent: {intent}\n"
                        "Provide a concise recommendation summary for the traveler."
                    )
                }
            ]

            response = genai.chat.completions.create(
                model=settings.GEMINI_MODEL,
                messages=messages,
                max_output_tokens=350
            )

            if hasattr(response, "choices") and response.choices:
                choice = response.choices[0]
                message = getattr(choice, "message", None)
                if message is not None:
                    return getattr(message, "content", str(message))
                return str(choice)

            if hasattr(response, "last"):
                return response.last

        except Exception as exc:
            return f"Gemini reasoning unavailable: {exc}"

    return f"Based on retrieved data, the area seems suitable for {intent.get('persona', 'general')} travelers."
