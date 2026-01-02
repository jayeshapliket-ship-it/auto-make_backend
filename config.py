import os
from pathlib import Path

# Google OAuth Scopes
SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/spreadsheets"
]

# Default configuration values (can be overridden via environment variables or API parameters)
DEFAULT_DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID", "1loWpKn_HFqeLEKt2p0Uk-R6Q3Nq87xtB")
DEFAULT_CLIENT_SECRETS_FILE = os.getenv("CLIENT_SECRETS_FILE", "client_secret.json")
DEFAULT_TOKEN_FILE = os.getenv("TOKEN_FILE", "token.json")
DEFAULT_SHEET_ID = os.getenv("SHEET_ID", "")
DEFAULT_SHEET_NAME = os.getenv("SHEET_NAME", "Releases")
DEFAULT_ENVIRONMENT = os.getenv("ENVIRONMENT", "production")

# Legacy support
DRIVE_FOLDER_ID = DEFAULT_DRIVE_FOLDER_ID


