# backend/app/utils/text_processing.py

def clean_text(text: str):
    return text.lower().strip()


def combine_texts(data_list):
    return " ".join([str(x) for x in data_list])