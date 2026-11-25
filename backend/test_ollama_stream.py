
# from unittest.mock import patch

# from app.llm.ollama_client import OllamaClient


# def test_generate_stream_returns_fragments():
#     client = OllamaClient()

#     mock_data = [
#         '{"response":"Hello","done":false}',
#         '{"response":" world","done":false}',
#         '{"response":"","done":true}',
#     ]

#     class MockResponse:
#         def __enter__(self):
#             return self

#         def __exit__(self, *args):
#             return None

#         def raise_for_status(self):
#             pass

#         def iter_lines(self):
#             return iter(mock_data)

#     with patch("app.llm.ollama_client.httpx.stream") as mock_stream:
#         mock_stream.return_value = MockResponse()

#         result = list(client.generate_stream("Test prompt"))

#     assert result == ["Hello", " world"]
