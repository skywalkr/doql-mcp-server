import unittest
from unittest.mock import patch

import httpx

from doql_mcp.client import DOQL_PATH, Device42Client
from doql_mcp.config import Device42Settings


class ClientDoqlTests(unittest.IsolatedAsyncioTestCase):
    async def test_query_output_formats(self) -> None:
        query = "SELECT name, id FROM view_device_v2 LIMIT 1"
        cases = (
            ("csv", "name,id\nexample,1066\n", {"header": "yes"}),
            ("json", '[{"name":"example","id":1066}]', {}),
        )
        for output_type, body, extra_params in cases:
            with self.subTest(output_type=output_type):
                requests: list[httpx.Request] = []

                def handler(request: httpx.Request) -> httpx.Response:
                    requests.append(request)
                    return httpx.Response(200, text=body)

                async_client = httpx.AsyncClient
                with patch("doql_mcp.client.httpx.AsyncClient") as factory:
                    factory.side_effect = lambda **kwargs: async_client(
                        transport=httpx.MockTransport(handler), **kwargs
                    )
                    async with Device42Client(Device42Settings(base_url="https://example.test")) as client:
                        result = await client.run_doql(query, output_type)

                self.assertEqual(result, body)
                self.assertEqual(len(requests), 1)
                self.assertEqual(requests[0].url.path, DOQL_PATH)
                self.assertEqual(
                    dict(requests[0].url.params),
                    {"query": query, "output_type": output_type, **extra_params},
                )


if __name__ == "__main__":
    unittest.main()
