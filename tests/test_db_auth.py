import os
import unittest
from unittest.mock import MagicMock, patch
from core.db import DB_Manager

class DatabaseAuthTests(unittest.TestCase):
    def setUp(self):
        self.previous = DB_Manager._client, DB_Manager._authenticated
        DB_Manager._client = None
        DB_Manager._authenticated = False

    def tearDown(self):
        DB_Manager._client, DB_Manager._authenticated = self.previous

    def test_password_login_once_and_reuse(self):
        client = MagicMock()
        env = {"SUPABASE_ENDPOINT": "https://example.supabase.co", "SUPABASE_PUBLIC_KEY": "public", "SUPABASE_EMAIL": "ingest@example.com", "SUPABASE_PASSWORD": "test-password"}
        with patch.dict(os.environ, env, clear=True), patch("core.db.create_client", return_value=client) as create:
            self.assertIs(DB_Manager._authenticate(), client)
            self.assertIs(DB_Manager._authenticate(), client)
            create.assert_called_once_with(env["SUPABASE_ENDPOINT"], "public")
            client.auth.sign_in_with_password.assert_called_once_with({"email": "ingest@example.com", "password": "test-password"})

    def test_missing_password_fails_without_sign_in(self):
        client = MagicMock()
        with patch.dict(os.environ, {"SUPABASE_ENDPOINT": "https://example.supabase.co", "SUPABASE_PUBLIC_KEY": "public", "SUPABASE_EMAIL": "ingest@example.com"}, clear=True), patch("core.db.create_client", return_value=client):
            with self.assertRaisesRegex(ValueError, "SUPABASE_PASSWORD"):
                DB_Manager._authenticate()
            client.auth.sign_in_with_password.assert_not_called()

    def test_failed_login_is_not_cached(self):
        client = MagicMock()
        client.auth.sign_in_with_password.side_effect = ValueError("Invalid login")
        with patch.dict(os.environ, {"SUPABASE_ENDPOINT": "url", "SUPABASE_PUBLIC_KEY": "public", "SUPABASE_EMAIL": "email", "SUPABASE_PASSWORD": "password"}, clear=True), patch("core.db.create_client", return_value=client):
            with self.assertRaisesRegex(ValueError, "Invalid login"):
                DB_Manager._authenticate()
            self.assertFalse(DB_Manager._authenticated)

if __name__ == "__main__":
    unittest.main()
