import base64
import unittest
from unittest.mock import patch

import httpx

from doql_mcp.client import DICTIONARY_PATH, TOKEN_PATH, Device42Client
from doql_mcp.config import Device42Settings


def basic_header(username: str, password: str) -> str:
    credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {credentials}"


class SettingsTests(unittest.TestCase):
    def settings(self, **env: str) -> Device42Settings:
        with patch.dict("os.environ", {"API_BASE_URL": "https://example.test/", **env}, clear=True):
            return Device42Settings.from_env()

    def test_selected_auth_type_ignores_other_credentials(self) -> None:
        credentials = {
            "AUTH_USERNAME": "user",
            "AUTH_PASSWORD": "password",
            "AUTH_CLIENT_ID": "key",
            "AUTH_CLIENT_SECRET": "secret",
        }
        basic = self.settings(AUTH_TYPE="basic", **credentials)
        self.assertEqual((basic.username, basic.password), ("user", "password"))
        self.assertIsNone(basic.client_key)
        self.assertIsNone(basic.client_secret)
        self.assertEqual(basic.base_url, "https://example.test")

        tauth = self.settings(AUTH_TYPE="tauth", **credentials)
        self.assertEqual((tauth.client_key, tauth.client_secret), ("key", "secret"))
        self.assertIsNone(tauth.username)
        self.assertIsNone(tauth.password)

    def test_missing_or_invalid_auth_type_is_rejected(self) -> None:
        for value in ("", "other"):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, "AUTH_TYPE"):
                self.settings(AUTH_TYPE=value)

    def test_selected_credential_pair_is_required(self) -> None:
        cases = (
            ("basic", {}, "AUTH_USERNAME and AUTH_PASSWORD"),
            ("basic", {"AUTH_USERNAME": "user"}, "AUTH_USERNAME and AUTH_PASSWORD"),
            ("basic", {"AUTH_PASSWORD": "password"}, "AUTH_USERNAME and AUTH_PASSWORD"),
            ("tauth", {}, "AUTH_CLIENT_ID and AUTH_CLIENT_SECRET"),
            ("tauth", {"AUTH_CLIENT_ID": "key"}, "AUTH_CLIENT_ID and AUTH_CLIENT_SECRET"),
            ("tauth", {"AUTH_CLIENT_SECRET": "secret"}, "AUTH_CLIENT_ID and AUTH_CLIENT_SECRET"),
        )
        for auth_type, credentials, message in cases:
            with self.subTest(auth_type=auth_type, credentials=credentials):
                with self.assertRaisesRegex(RuntimeError, message):
                    self.settings(AUTH_TYPE=auth_type, **credentials)


class ClientAuthTests(unittest.IsolatedAsyncioTestCase):
    async def test_authentication_flows(self) -> None:
        for auth_type in ("basic", "tauth"):
            with self.subTest(auth_type=auth_type):
                requests: list[httpx.Request] = []

                def handler(request: httpx.Request) -> httpx.Response:
                    requests.append(request)
                    if request.url.path == TOKEN_PATH:
                        return httpx.Response(200, json={"token": "test-token"})
                    return httpx.Response(200, json={})

                with patch.dict(
                    "os.environ",
                    {
                        "API_BASE_URL": "https://example.test",
                        "AUTH_TYPE": auth_type,
                        "AUTH_USERNAME": "user",
                        "AUTH_PASSWORD": "password",
                        "AUTH_CLIENT_ID": "key",
                        "AUTH_CLIENT_SECRET": "secret",
                    },
                    clear=True,
                ):
                    settings = Device42Settings.from_env()

                async_client = httpx.AsyncClient
                with patch("doql_mcp.client.httpx.AsyncClient") as factory:
                    factory.side_effect = lambda **kwargs: async_client(
                        transport=httpx.MockTransport(handler), **kwargs
                    )
                    async with Device42Client(settings) as client:
                        await client.get_dictionary()

                if auth_type == "basic":
                    self.assertEqual([r.url.path for r in requests], [DICTIONARY_PATH])
                    self.assertEqual(requests[0].headers["Authorization"], basic_header("user", "password"))
                else:
                    self.assertEqual([r.url.path for r in requests], [TOKEN_PATH, DICTIONARY_PATH])
                    self.assertEqual(requests[0].headers["Authorization"], basic_header("key", "secret"))
                    self.assertEqual(requests[1].headers["Authorization"], "Bearer test-token")


if __name__ == "__main__":
    unittest.main()
