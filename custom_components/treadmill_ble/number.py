"""Target speed and incline."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, UnitOfSpeed
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import TreadmillConfigEntry
from .const import DOMAIN
from .device import TreadmillDevice, TreadmillError
from .entity import TreadmillEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: TreadmillConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    device = entry.runtime_data
    async_add_entities([TreadmillTargetSpeed(device)])

    @callback
    def add_incline() -> None:
        """Only a treadmill that reports an incline range gets the incline number."""
        if device.incline_range is not None:
            remove_listener()
            async_add_entities([TreadmillTargetIncline(device, device.incline_range)])

    remove_listener = device.add_listener(add_incline)
    entry.async_on_unload(remove_listener)


class TreadmillTargetSpeed(TreadmillEntity, NumberEntity):
    """Target speed – the range is reported by the treadmill (FitShow)."""

    _attr_device_class = NumberDeviceClass.SPEED
    _attr_native_unit_of_measurement = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX

    def __init__(self, device: TreadmillDevice) -> None:
        super().__init__(device, "target_speed")

    @property
    def available(self) -> bool:
        return super().available and self._device.controller is not None

    @property
    def native_min_value(self) -> float:
        return self._device.speed_range[0]

    @property
    def native_max_value(self) -> float:
        return self._device.speed_range[1]

    @property
    def native_value(self) -> float | None:
        # While running, show the actual speed, otherwise the last target
        if self._device.running and (speed := self._device.data.get("speed")):
            return round(speed, 1)
        return self._device.data.get("target_speed")

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self._device.async_set_speed(value)
        except TreadmillError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=err.translation_key,
                translation_placeholders=err.placeholders,
            ) from err


class TreadmillTargetIncline(TreadmillEntity, NumberEntity):
    """Target incline – the range is reported by the treadmill (FitShow)."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, device: TreadmillDevice, incline_range: tuple[float, float]) -> None:
        super().__init__(device, "target_incline")
        self._attr_native_min_value, self._attr_native_max_value = incline_range

    @property
    def native_value(self) -> float | None:
        return self._device.data.get("incline")

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self._device.async_set_incline(value)
        except TreadmillError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=err.translation_key,
                translation_placeholders=err.placeholders,
            ) from err
