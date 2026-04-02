# backend/app/utils/helpers.py

def safe_get(d, key, default=None):
    return d.get(key, default)