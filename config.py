import os
from dotenv import load_dotenv

load_dotenv()

# Asterisk Manager Interface (AMI)
AMI_HOST = os.getenv("AMI_HOST", "127.0.0.1")
AMI_PORT = int(os.getenv("AMI_PORT", "5038"))
AMI_USER = os.getenv("AMI_USER", "retool")
AMI_SECRET = os.getenv("AMI_SECRET", "")

# Asterisk REST Interface (ARI)
ARI_HOST = os.getenv("ARI_HOST", "127.0.0.1")
ARI_PORT = int(os.getenv("ARI_PORT", "8089"))
ARI_USER = os.getenv("ARI_USER", "")
ARI_PASS = os.getenv("ARI_PASS", "")

# Base de datos (MySQL - FreePBX)
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "reportuser")
DB_PASS = os.getenv("DB_PASS", "")
DB_NAME = os.getenv("DB_NAME", "asteriskcdrdb")

# API
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
