import json
import os

from google.oauth2.credentials import Credentials

from core.config import Config


def get_credentials(scopes):
    """Use the GitHub Actions secret when present, or the local authorized token."""
    token_json = os.getenv("GOOGLE_TOKEN_JSON")
    if token_json:
        data = json.loads(token_json)
    else:
        with open(Config.GOOGLE_TOKEN_PATH, "r") as file:
            data = json.load(file)
    data.setdefault("token_uri", Config.GOOGLE_TOKEN_URI)
    return Credentials.from_authorized_user_info(data, list(scopes))
