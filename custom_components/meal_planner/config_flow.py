"""Set up Meal Planner, and its options."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_LIST,
    CONF_PANTRY,
    CONF_SERVINGS,
    CONF_VOTERS,
    DEFAULT_PANTRY,
    DEFAULT_SERVINGS,
    DOMAIN,
)


def _form(hass: HomeAssistant, now: dict[str, Any]) -> vol.Schema:
    target = now.get(CONF_LIST) or ("todo.shopping_list" if hass.states.get("todo.shopping_list") else vol.UNDEFINED)
    return vol.Schema(
        {
            vol.Required(CONF_LIST, default=target): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
            vol.Required(CONF_SERVINGS, default=now.get(CONF_SERVINGS, DEFAULT_SERVINGS)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=20, step=1, mode=selector.NumberSelectorMode.BOX)
            ),
            vol.Optional(CONF_PANTRY, default=now.get(CONF_PANTRY, DEFAULT_PANTRY)): selector.TextSelector(
                selector.TextSelectorConfig(multiple=True)
            ),
            vol.Optional(CONF_VOTERS, default=now.get(CONF_VOTERS, [])): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person", multiple=True)
            ),
        }
    )


class MealPlannerFlow(ConfigFlow, domain=DOMAIN):
    """Ask where the groceries go."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the one form there is."""
        if user_input is not None:
            return self.async_create_entry(title="Meal Planner", data={}, options=user_input)
        return self.async_show_form(step_id="user", data_schema=_form(self.hass, {}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options form."""
        return MealPlannerOptions()


class MealPlannerOptions(OptionsFlow):
    """The same form, later."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show or save the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="init", data_schema=_form(self.hass, dict(self.config_entry.options)))
