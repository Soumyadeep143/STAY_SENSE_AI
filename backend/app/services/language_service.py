# backend/app/services/language_service.py

def format_languages(languages):
    if not languages:
        return "English"

    return ", ".join(languages)