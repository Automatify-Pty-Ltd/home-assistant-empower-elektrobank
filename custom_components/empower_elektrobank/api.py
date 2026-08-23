"""Read-only client for the local ElektroBank web API."""

from __future__ import annotations

from dataclasses import dataclass
from http.cookies import Morsel
from typing import Any
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout

REQUEST_TIMEOUT = ClientTimeout(total=10)


class ElektrobankApiError(Exception):
    """Base ElektroBank API error."""


class ElektrobankAuthenticationError(ElektrobankApiError):
    """The ElektroBank rejected the configured credentials."""


class ElektrobankConnectionError(ElektrobankApiError):
    """The ElektroBank could not be reached or returned invalid data."""


@dataclass(frozen=True, slots=True)
class ElektrobankData:
    """Normalized live power-flow values from an ElektroBank."""

    battery_soc: float
    battery_power: float
    battery_mode: str
    solar_power: float
    house_power: float
    grid_power: float


def normalize_host(host: str) -> str:
    """Return a normalized host without a scheme or trailing slash."""
    value = host.strip().rstrip("/")
    if not value:
        raise ElektrobankConnectionError("Host is empty")

    parsed = urlsplit(value if "://" in value else f"http://{value}")
    if parsed.scheme != "http" or not parsed.hostname:
        raise ElektrobankConnectionError("ElektroBank local API must use HTTP")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ElektrobankConnectionError("Host must not include a path")

    return parsed.netloc.lower()


def _number(payload: dict[str, Any], key: str) -> float:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ElektrobankConnectionError(f"Missing numeric field: {key}")
    return float(value)


class ElektrobankApi:
    """Authenticate and poll the documented local read-only web UI API."""

    def __init__(
        self,
        session: ClientSession,
        host: str,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self.host = normalize_host(host)
        self._base_url = f"http://{self.host}"
        self._username = username
        self._password = password
        self._cookie_header: str | None = None

    @staticmethod
    def _cookie_value(response: ClientResponse) -> str | None:
        cookies: list[str] = []
        for name, morsel in response.cookies.items():
            typed_morsel: Morsel[str] = morsel
            cookies.append(f"{name}={typed_morsel.value}")
        return "; ".join(cookies) or None

    async def async_login(self) -> None:
        """Create a read-only local web session."""
        try:
            async with self._session.post(
                f"{self._base_url}/api/login/",
                json={"username": self._username, "password": self._password},
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status in (401, 403):
                    raise ElektrobankAuthenticationError("Invalid credentials")
                if response.status != 200:
                    raise ElektrobankConnectionError(
                        f"Login returned HTTP {response.status}"
                    )
                await response.read()
                self._cookie_header = self._cookie_value(response)
        except ElektrobankApiError:
            raise
        except (ClientError, TimeoutError) as err:
            raise ElektrobankConnectionError(str(err)) from err

        if not self._cookie_header:
            raise ElektrobankAuthenticationError("Login did not create a session")

    async def _async_get_picture(self) -> dict[str, Any]:
        if self._cookie_header is None:
            await self.async_login()

        try:
            async with self._session.get(
                f"{self._base_url}/api/operation/picture/",
                headers={"Cookie": self._cookie_header or ""},
                timeout=REQUEST_TIMEOUT,
            ) as response:
                if response.status in (401, 403):
                    raise ElektrobankAuthenticationError("Session expired")
                if response.status != 200:
                    raise ElektrobankConnectionError(
                        f"Live data returned HTTP {response.status}"
                    )
                payload = await response.json(content_type=None)
        except ElektrobankApiError:
            raise
        except (ClientError, TimeoutError, ValueError) as err:
            raise ElektrobankConnectionError(str(err)) from err

        if not isinstance(payload, dict):
            raise ElektrobankConnectionError("Live data response is not an object")
        return payload

    async def async_get_data(self) -> ElektrobankData:
        """Fetch and normalize the live power-flow picture."""
        try:
            payload = await self._async_get_picture()
        except ElektrobankAuthenticationError:
            self._cookie_header = None
            await self.async_login()
            payload = await self._async_get_picture()

        solar = payload.get("solar")
        battery = payload.get("battery")
        house = payload.get("house")
        grid = payload.get("grid")
        if not all(isinstance(item, dict) for item in (solar, battery, house, grid)):
            raise ElektrobankConnectionError("Live data is missing power-flow sections")

        mode = battery.get("mode")
        if not isinstance(mode, str) or not mode:
            mode = "unknown"

        return ElektrobankData(
            battery_soc=_number(battery, "level"),
            battery_power=_number(battery, "load"),
            battery_mode=mode.lower(),
            solar_power=_number(solar, "load"),
            house_power=_number(house, "load"),
            grid_power=_number(grid, "load"),
        )
