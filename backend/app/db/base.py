# backend/app/db/base.py

class BaseDB:
    """
    Base class for database connections (future expansion).
    """

    def connect(self):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError