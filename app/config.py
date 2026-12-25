import os

from dotenv import load_dotenv

load_dotenv(override=False) # 기존 환경 변수 우선

APP_NAME = os.getenv("APP_NAME", "railway-task-api")
APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() == "true"
DATABASE_URL = os.getenv("DATABASE_URL")