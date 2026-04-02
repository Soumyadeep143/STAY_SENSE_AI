# backend/app/models/domain.py

from typing import List


class Intent:
    def __init__(self, location: str, persona: str, priority: List[str]):
        self.location = location
        self.persona = persona
        self.priority = priority