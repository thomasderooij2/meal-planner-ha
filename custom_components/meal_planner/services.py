"""The actions. The page, automations and Claude all use these."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN, MEALS
from .importer import ImportFailed, import_recipe
from .planner import Planner, vote_week


def _web_address(value: Any) -> str | None:
    """Only http and https: the page makes a link of it."""
    return cv.url(value) if value else None


_TEXT = vol.All(vol.Any(None, cv.string), lambda value: (value or "").strip())
_NAME = vol.All(cv.string, str.strip, vol.Length(min=1, max=200))
_SERVINGS = vol.All(vol.Coerce(float), vol.Range(min=0.5, max=100))
_INGREDIENT = vol.Any(
    vol.All(str, str.strip, vol.Length(min=1)),
    vol.Schema(
        {
            vol.Required("name"): _NAME,
            vol.Optional("quantity"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0))),
            vol.Optional("unit"): vol.Any(None, str),
            vol.Optional("note"): vol.Any(None, str),
        }
    ),
)


def _lines(value: Any) -> Any:
    """Accept one block of text with a line per item too."""
    return [line.strip() for line in value.splitlines() if line.strip()] if isinstance(value, str) else value


_DETAILS = {
    vol.Optional("description"): _TEXT,
    vol.Optional("servings"): vol.All(vol.Coerce(float), vol.Range(min=1, max=100)),
    vol.Optional("total_time"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1, max=20000))),
    vol.Optional("price"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=10000))),
    vol.Optional("tags"): vol.All(cv.ensure_list_csv, [cv.string]),
    vol.Optional("steps"): vol.All(_lines, [vol.All(cv.string, str.strip, vol.Length(min=1))]),
    vol.Optional("source_url"): _web_address,
    vol.Optional("image_url"): _web_address,
    vol.Optional("notes"): _TEXT,
    vol.Optional("favorite"): cv.boolean,
}
_INGREDIENTS = vol.All(_lines, [_INGREDIENT])
_PERIOD = {vol.Optional("start_date"): cv.date, vol.Optional("end_date"): cv.date}


def loaded(hass: HomeAssistant) -> Planner:
    """Return the planner, or say that it is not running."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError("Meal Planner is not set up")


def _period(data: dict[str, Any]) -> tuple[date, date]:
    """Default to the seven days from today."""
    start = data.get("start_date") or dt_util.now().date()
    end = data.get("end_date") or start + timedelta(days=6)
    if end < start:
        raise ServiceValidationError("The end date is before the start date")
    return start, end


def _short(recipe: dict[str, Any]) -> dict[str, Any]:
    fields = ("id", "name", "servings", "total_time", "price", "tags", "favorite", "source_url")
    return {key: recipe[key] for key in fields}


def _with_warning(answer: dict[str, Any], problem: str | None) -> dict[str, Any]:
    return {**answer, "warning": problem} if problem else answer


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def add_recipe(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        recipe, problem = await planner.add_recipe(call.data)
        return _with_warning({"recipe": recipe}, problem)

    async def import_from_url(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        try:
            found = await import_recipe(hass, call.data["url"])
        except ImportFailed as err:
            raise ServiceValidationError(str(err)) from err
        found.update({key: call.data[key] for key in ("name", "tags") if key in call.data})
        recipe, problem = await planner.add_recipe(found)
        return _with_warning({"recipe": recipe}, problem)

    async def update_recipe(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        data = dict(call.data)
        recipe, problem = await planner.update_recipe(data.pop("recipe"), data)
        return _with_warning({"recipe": recipe}, problem)

    async def delete_recipe(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        return {"deleted": _short(await planner.delete_recipe(call.data["recipe"]))}

    async def get_recipes(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        return {"recipes": [_short(recipe) for recipe in planner.search(**call.data)]}

    async def get_recipe(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        return {"recipe": planner.find(call.data["recipe"])}

    def meal(planner: Planner, entry: dict[str, Any]) -> dict[str, Any]:
        return {**entry, "title": planner.title(entry), "price": planner.price(entry)}

    async def get_plan(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        start, end = _period(call.data)
        meals = [meal(planner, entry) for entry in planner.planned(start, end)]
        return {
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "meals": meals,
            "total_price": round(sum(entry["price"] or 0 for entry in meals), 2),
            "currency": hass.config.currency,
            "no_price": sorted({entry["title"] for entry in meals if entry["recipe_id"] and entry["price"] is None}),
        }

    async def plan_meal(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        data = call.data
        entry = await planner.plan_meal(
            data["date"],
            data["meal"],
            data.get("recipe"),
            data.get("title"),
            data.get("servings"),
            data["note"],
            data["replace"],
        )
        return {"meal": meal(planner, entry)}

    async def update_meal(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        data = dict(call.data)
        return {"meal": meal(planner, await planner.update_meal(data.pop("entry_id"), data))}

    async def remove_meal(planner: Planner, call: ServiceCall) -> None:
        await planner.remove_meal(call.data["entry_id"])

    async def get_groceries(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        lines, _ = planner.needed(*_period(call.data), call.data["include_added"])
        return {"items": [{key: line[key] for key in ("name", "text", "recipes", "pantry")} for line in lines]}

    async def add_groceries(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        return await planner.shop(
            *_period(call.data),
            call.context,
            call.data.get("list"),
            call.data.get("only"),
            call.data.get("exclude"),
            call.data["include_added"],
        )

    async def vote(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        week = call.data.get("week") or vote_week()
        await planner.vote(call.data["person"], week, call.data["recipes"], call.data["away"])
        return planner.result(week)

    async def get_votes(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        return planner.result(call.data.get("week") or vote_week())

    async def plan_votes(planner: Planner, call: ServiceCall) -> dict[str, Any]:
        answer = await planner.plan_votes(call.data.get("week") or vote_week())
        return {**answer, "added": [meal(planner, entry) for entry in answer["added"]]}

    def register(
        name: str,
        handler: Callable[[Planner, ServiceCall], Awaitable[dict[str, Any] | None]],
        schema: dict[Any, Any],
        response: SupportsResponse = SupportsResponse.OPTIONAL,
    ) -> None:
        async def run(call: ServiceCall) -> dict[str, Any] | None:
            answer = await handler(loaded(hass), call)
            return answer if call.return_response else None

        hass.services.async_register(DOMAIN, name, run, vol.Schema(schema), response)

    recipe = {vol.Required("recipe"): cv.string}
    again = {vol.Optional("include_added", default=False): cv.boolean}
    register("add_recipe", add_recipe, {vol.Required("name"): _NAME, vol.Required("ingredients"): _INGREDIENTS, **_DETAILS})
    register(
        "import_recipe",
        import_from_url,
        {
            vol.Required("url"): cv.url,
            vol.Optional("name"): _NAME,
            vol.Optional("tags"): vol.All(cv.ensure_list_csv, [cv.string]),
        },
    )
    register(
        "update_recipe",
        update_recipe,
        {**recipe, vol.Optional("name"): _NAME, vol.Optional("ingredients"): _INGREDIENTS, **_DETAILS},
    )
    register("delete_recipe", delete_recipe, recipe)
    register(
        "get_recipes",
        get_recipes,
        {vol.Optional("text"): cv.string, vol.Optional("tag"): cv.string, vol.Optional("ingredient"): cv.string},
        SupportsResponse.ONLY,
    )
    register("get_recipe", get_recipe, recipe, SupportsResponse.ONLY)
    register("get_plan", get_plan, _PERIOD, SupportsResponse.ONLY)
    register(
        "plan_meal",
        plan_meal,
        {
            vol.Required("date"): cv.date,
            vol.Optional("meal", default="dinner"): vol.In(MEALS),
            vol.Optional("recipe"): cv.string,
            vol.Optional("title"): _NAME,
            vol.Optional("servings"): _SERVINGS,
            vol.Optional("note", default=""): _TEXT,
            vol.Optional("replace", default=False): cv.boolean,
        },
    )
    register(
        "update_planned_meal",
        update_meal,
        {
            vol.Required("entry_id"): cv.string,
            vol.Optional("date"): cv.date,
            vol.Optional("meal"): vol.In(MEALS),
            vol.Optional("servings"): _SERVINGS,
            vol.Optional("note"): _TEXT,
        },
    )
    register("remove_planned_meal", remove_meal, {vol.Required("entry_id"): cv.string}, SupportsResponse.NONE)
    register("get_groceries", get_groceries, {**_PERIOD, **again}, SupportsResponse.ONLY)
    register(
        "add_groceries",
        add_groceries,
        {
            **_PERIOD,
            **again,
            vol.Optional("list"): cv.entity_domain("todo"),
            vol.Optional("only"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("exclude"): vol.All(cv.ensure_list, [cv.string]),
        },
    )
    week = {vol.Optional("week"): cv.date}
    register(
        "vote",
        vote,
        {
            **week,
            vol.Required("person"): cv.string,
            vol.Optional("recipes", default=[]): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("away", default=[]): vol.All(cv.ensure_list, [cv.date]),
        },
    )
    register("get_votes", get_votes, week, SupportsResponse.ONLY)
    register("plan_votes", plan_votes, week)
