# backend/app/db/session.py

from app.db.base import BaseDB


class DBSession(BaseDB):
    def __init__(self):
        self.connection = None

    def connect(self):
        # placeholder (add real DB later)
        self.connection = "connected"

    def close(self):
        self.connection = None