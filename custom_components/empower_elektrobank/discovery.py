"""Local network discovery for an Empower ElektroBank."""

from __future__ import annotations

import asyncio
import ipaddress

from aiohttp import ClientError, ClientSession, ClientTimeout

_DISCOVERY_MARKERS = (
    b"elektrobank 14 local control",
    b"empower elektrobank",
)
_PRIVATE_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
)
_REQUEST_TIMEOUT = ClientTimeout(total=0.8, connect=0.4)
_MAX_CONCURRENCY = 32
_MAX_RESPONSE_BYTES = 64 * 1024


class ElektrobankDiscoveryError(Exception):
    """The configured address cannot be used for bounded LAN discovery."""


def discovery_network(host: str) -> ipaddress.IPv4Network:
    """Return the bounded /24 network containing a private IPv4 address."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError as err:
        raise ElektrobankDiscoveryError(
            "Automatic discovery requires the current host to be an IPv4 address"
        ) from err
    if not isinstance(address, ipaddress.IPv4Address) or not any(
        address in network for network in _PRIVATE_NETWORKS
    ):
        raise ElektrobankDiscoveryError(
            "Automatic discovery is limited to private IPv4 networks"
        )
    return ipaddress.ip_network(f"{address}/24", strict=False)


async def async_discover_hosts(
    session: ClientSession,
    current_host: str,
) -> tuple[str, ...]:
    """Find ElektroBank web interfaces in the current private /24 network."""
    network = discovery_network(current_host)
    semaphore = asyncio.Semaphore(_MAX_CONCURRENCY)

    async def inspect(address: ipaddress.IPv4Address) -> str | None:
        async with semaphore:
            try:
                async with session.get(
                    f"http://{address}/",
                    allow_redirects=False,
                    timeout=_REQUEST_TIMEOUT,
                ) as response:
                    if response.status != 200:
                        return None
                    body = (await response.content.read(_MAX_RESPONSE_BYTES)).lower()
            except (ClientError, TimeoutError):
                return None
        return str(address) if any(marker in body for marker in _DISCOVERY_MARKERS) else None

    results = await asyncio.gather(*(inspect(address) for address in network.hosts()))
    return tuple(result for result in results if result is not None)
