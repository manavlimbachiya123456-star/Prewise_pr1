import os
from dotenv import load_dotenv

load_dotenv()


def get(name, default=""):
    return os.getenv(name, default)
