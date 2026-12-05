"""The polling gates of a GiroMilano stop.

Polling costs an API call per interval, so the two things that can raise the
cost are entities rather than settings, and they ship with the stop. An
`input_boolean` helper would have to be made by hand — Home Assistant exposes no
supported way for an integration to create one — and its id would then depend on
how the user spelled it, which is no good for an automation that has to find the
gate on its own.

- **Fast mode** narrows the interval for the minutes a user is actually walking
  to the stop; proximity automations flip it.
- **Polling** is the master gate, and the fair-use control: turned off, the stop
  is read only when someone asks for it.

Each switch owns its gate: the coordinator asks it whether that gate is open,
and it restores its own state, so a restart mid-commute does not silently drop
back to the slow cadence, nor resume polling a stop the user switched off.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import GiromilanoConfigEntry, GiromilanoUpdateCoordinator, stop_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GiromilanoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the two gate switches of the stop."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            GiromilanoFastModeSwitch(coordinator, entry),
            GiromilanoPollingSwitch(coordinator, entry),
        ]
    )


class GiromilanoGateSwitch(
    CoordinatorEntity[GiromilanoUpdateCoordinator], SwitchEntity, RestoreEntity
):
    """One user-owned gate on the polling cadence.

    Deliberately always available, like the diagnostics: this is the control a
    user reaches for exactly when polling is failing or paused, and Home
    Assistant skips service calls to unavailable entities.

    What the gate is before anything is restored is the subclass's business —
    `_attr_is_on` — and it is the state a stop that has never been switched
    starts in.
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the gate open or closed, as the subclass declares."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{self._unique_id_suffix}"
        self._attr_device_info = stop_device_info(entry)

    @property
    def available(self) -> bool:
        """Always report: the gate is the user's to set, whatever the API does."""
        return True

    @callback
    def _async_register_gate(self) -> None:
        """Hand the coordinator the gate this switch owns."""
        raise NotImplementedError

    async def async_added_to_hass(self) -> None:
        """Restore the gate, hand it to the coordinator and apply it.

        Applying it here is what makes a restored gate real from the first
        second: the tick the setup refresh scheduled was armed for the default
        cadence, and the restored state is only known now. Applying a gate is
        re-arming or cancelling that tick, so it never spends an API call.
        """
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._attr_is_on = last_state.state == STATE_ON
        self._async_register_gate()
        self.coordinator.async_apply_cadence()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Open the gate, reading the stop at once unless something else holds it."""
        await self._set_gate(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Close the gate. Polling stops here and no call is spent doing it."""
        await self._set_gate(False)

    async def _set_gate(self, is_on: bool) -> None:
        """Publish the gate and make it take effect.

        The next poll was scheduled before the flip, so re-arming the interval
        alone would leave the stop waiting out the old tick — minutes, which is
        the whole window the gate exists to close. The refresh asked for here
        re-schedules from the new interval, and it is awaited so that whoever
        flipped the gate is looking at data from the new cadence when the call
        returns. It is asked for only when the flip left polling active: opening
        a gate under another closed one must not quietly spend the call the
        closed gate was there to save.
        """
        self._attr_is_on = is_on
        self.async_write_ha_state()
        self.coordinator.async_apply_cadence()
        # Published before the fetch lands: the interval is armed now, and a
        # slow API must not leave the stop entities reporting the old gate.
        self.coordinator.async_update_listeners()
        if is_on and self.coordinator.polling_active:
            await self.coordinator.async_request_refresh()


class GiromilanoFastModeSwitch(GiromilanoGateSwitch):
    """Arm the fast polling cadence for one stop."""

    _attr_name = "Fast mode"
    _attr_icon = "mdi:speedometer"
    _attr_is_on = False
    _unique_id_suffix = "fast_mode"

    @callback
    def _async_register_gate(self) -> None:
        """Let the coordinator ask this switch before arming the fast tick."""
        self.coordinator.async_register_fast_mode(lambda: self.is_on)


class GiromilanoPollingSwitch(GiromilanoGateSwitch):
    """Allow polling for one stop at all."""

    _attr_name = "Polling"
    _attr_icon = "mdi:sync"
    # Polling is the integration's whole job, so it is on until a user turns it
    # off: a stop added today must not arrive already paused.
    _attr_is_on = True
    _unique_id_suffix = "polling"

    @callback
    def _async_register_gate(self) -> None:
        """Let the coordinator ask this switch before arming any tick."""
        self.coordinator.async_register_polling(lambda: self.is_on)
