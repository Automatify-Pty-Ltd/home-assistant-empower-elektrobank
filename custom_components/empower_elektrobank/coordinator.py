"""Update coordinator for Empower ElektroBank."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    ElektrobankApi,
    ElektrobankAuthenticationError,
    ElektrobankConnectionError,
    ElektrobankData,
)
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class ElektrobankCoordinator(DataUpdateCoordinator[ElektrobankData]):
    """Coordinate a single local poll for all ElektroBank sensors."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: ElektrobankApi,
    ) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
            always_update=False,
        )
        self.api = api

    async def _async_update_data(self) -> ElektrobankData:
        try:
            return await self.api.async_get_data()
        except ElektrobankAuthenticationError as err:
            raise ConfigEntryAuthFailed from err
        except ElektrobankConnectionError as err:
            raise UpdateFailed(f"Unable to read ElektroBank: {err}") from err
