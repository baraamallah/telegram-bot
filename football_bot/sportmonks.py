from __future__ import annotations

from typing import Any

import httpx

DEFAULT_INCLUDES = "participants;scores;venue;periods;events;league"


class SportmonksClient:
    def __init__(
        self,
        api_token: str,
        base_url: str = "https://api.sportmonks.com/v3/football",
        timeout: float = 20.0,
    ) -> None:
        self._api_token = api_token
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=timeout)

    async def close(self) -> None:
        await self._client.aclose()

    async def livescores(self) -> dict[str, Any]:
        return await self._get(
            "/livescores",
            params={"includes": DEFAULT_INCLUDES},
        )

    async def fixture(self, fixture_id: int) -> dict[str, Any]:
        return await self._get(
            f"/fixtures/{fixture_id}",
            params={"includes": DEFAULT_INCLUDES},
        )

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        request_params = dict(params or {})
        request_params["api_token"] = self._api_token

        response = await self._client.get(f"{self._base_url}{path}", params=request_params)
        response.raise_for_status()
        payload = response.json()

        if not isinstance(payload, dict):
            raise ValueError("Sportmonks returned an unexpected response shape.")
        return payload
