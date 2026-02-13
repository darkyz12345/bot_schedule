import aiohttp
from typing import Any

class APIClientError(Exception):
    pass

class APIClient:
    def __init__(self, base_url: str, session: aiohttp.ClientSession):
        self._base_url = base_url.rstrip("/")
        self._session = session

    async def get(self, endpoint: str, params: dict | None = None) -> dict[str, Any]:
        url=f"{self._base_url}{endpoint}"
        try:
            async with self._session.get(url, params=params) as responce:
                responce.raise_for_status()
                try:
                    return await responce.json()
                except aiohttp.ContentTypeError as e:
                    text = await responce.text()
                    raise APIClientError(f"Invalid JSON responce from {url}: {text[:200]}") from e
        except aiohttp.ClientResponseError as e:
            raise APIClientError(f"HTTP error {e.status} while requesting {url}") from e
        except aiohttp.ClientError as e:
            raise APIClientError(f"Connection error while requesting {url}") from e