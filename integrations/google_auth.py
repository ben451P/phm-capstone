import json
import os

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials

from core.config import Config


def get_credentials(scopes):
    """Load offline OAuth credentials; Google clients refresh access tokens as needed.

    Individual environment values take precedence over GOOGLE_TOKEN_JSON and the
    legacy token file. Neither .env nor token.json needs access-token updates.
    """
    load_dotenv(Config.ENV_PATH, override=False)
    fields = {
        "client_id": "GOOGLE_CLIENT_ID",
        "client_secret": "GOOGLE_CLIENT_SECRET",
        "refresh_token": "GOOGLE_REFRESH_TOKEN",
    }
    data = {field: os.getenv(name, "").strip() for field, name in fields.items()}
    token_json = os.getenv("GOOGLE_TOKEN_JSON")
    if any(data.values()):
        missing = [name for field, name in fields.items() if not data[field]]
        if missing:
            raise ValueError("Missing Google OAuth environment variables: " + ", ".join(missing))
    elif token_json:
        try:
            data = json.loads(token_json)
        except json.JSONDecodeError:
            raise ValueError("GOOGLE_TOKEN_JSON must contain valid JSON.") from None
    else:
        if not Config.GOOGLE_TOKEN_PATH.exists():
            raise ValueError(
                "Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REFRESH_TOKEN "
                "in .env or the process environment, or provide GOOGLE_TOKEN_JSON."
            )
        with open(Config.GOOGLE_TOKEN_PATH, "r") as file:
            data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Google OAuth credentials must be a JSON object.")
    missing = [field for field in fields if not data.get(field)]
    if missing:
        raise ValueError("Missing Google OAuth credential fields: " + ", ".join(missing))
    # Start without a cached access token so each runner obtains a fresh one.
    # The Google API client also refreshes it automatically during longer runs.
    return Credentials(
        token=None,
        refresh_token=data["refresh_token"],
        token_uri=Config.GOOGLE_TOKEN_URI,
        client_id=data["client_id"],
        client_secret=data["client_secret"],
        scopes=list(scopes),
    )
