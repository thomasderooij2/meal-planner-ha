"""The plan as a calendar."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .planner import Planner, PlannerEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: PlannerEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the calendar."""
    async_add_entities([PlanCalendar(entry.runtime_data)])


class PlanCalendar(CalendarEntity):
    """Every planned meal is an event of a whole day."""

    _attr_has_entity_name = True
    _attr_translation_key = "plan"

    def __init__(self, planner: Planner) -> None:
        self._planner = planner
        self._attr_unique_id = f"{planner.entry.entry_id}_plan"

    async def async_added_to_hass(self) -> None:
        """Follow the plan."""
        await super().async_added_to_hass()
        self.async_on_remove(self._planner.listen(self.async_write_ha_state))

    def _event(self, entry: dict[str, Any]) -> CalendarEvent:
        day = date.fromisoformat(entry["date"])
        recipe = self._planner.recipes.get(entry["recipe_id"] or "")
        about = [entry["note"], recipe["source_url"] if recipe else None]
        title = self._planner.title(entry)
        return CalendarEvent(
            start=day,
            end=day + timedelta(days=1),
            summary=title if entry["meal"] == "dinner" else f"{entry['meal'].capitalize()}: {title}",
            description="\n".join(line for line in about if line) or None,
            uid=entry["id"],
        )

    @property
    def event(self) -> CalendarEvent | None:
        """The next meal, dinner first when today has more."""
        today = dt_util.now().date()
        coming = self._planner.planned(today, today + timedelta(days=366))
        first = [entry for entry in coming if entry["date"] == coming[0]["date"]]
        return self._event(first[-1]) if first else None

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        """Return the meals in a period. The end itself is not part of it."""
        start = dt_util.as_local(start_date).date()
        end = (dt_util.as_local(end_date) - timedelta(microseconds=1)).date()
        return [self._event(entry) for entry in self._planner.planned(start, end)]
