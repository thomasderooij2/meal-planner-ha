"""What is for dinner, for dashboards, automations and voice."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .planner import Planner, PlannerEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: PlannerEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensor."""
    async_add_entities([DinnerToday(entry.runtime_data)])


class DinnerToday(SensorEntity):
    """The name of today's dinner; unknown when nothing is planned."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "dinner_today"

    def __init__(self, planner: Planner) -> None:
        self._planner = planner
        self._attr_unique_id = f"{planner.entry.entry_id}_dinner_today"

    async def async_added_to_hass(self) -> None:
        """Follow the plan, and the date."""
        self.async_on_remove(self._planner.listen(self.async_write_ha_state))
        self.async_on_remove(async_track_time_change(self.hass, self._new_day, hour=0, minute=0, second=0))

    @callback
    def _new_day(self, now: datetime) -> None:
        self.async_write_ha_state()

    def _dinners(self) -> list[dict[str, Any]]:
        today = dt_util.now().date()
        return [entry for entry in self._planner.planned(today, today) if entry["meal"] == "dinner"]

    @property
    def native_value(self) -> str | None:
        """Return the name."""
        return ", ".join(self._planner.title(entry) for entry in self._dinners())[:255] or None

    @property
    def entity_picture(self) -> str | None:
        """Return the photo of the recipe."""
        for entry in self._dinners():
            recipe = self._planner.recipes.get(entry["recipe_id"] or "")
            if recipe and recipe["image"]:
                return f"/api/meal_planner/image/{recipe['image']}"
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return details of the first dinner."""
        for entry in self._dinners():
            recipe = self._planner.recipes.get(entry["recipe_id"] or "")
            return {
                "servings": entry["servings"],
                "total_time": recipe["total_time"] if recipe else None,
                "source_url": recipe["source_url"] if recipe else None,
            }
        return {}
