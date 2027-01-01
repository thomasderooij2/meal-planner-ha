"""Meal Planner: recipes, a week plan and the groceries for it, all inside Home Assistant."""

from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import voluptuous as vol
from aiohttp import web
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .const import CONF_LIST, DOMAIN
from .importer import MAX_IMAGE, ImportFailed, image_type
from .planner import Planner, PlannerEntry, vote_week
from .services import async_setup_services, loaded

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.CALENDAR, Platform.SENSOR]
PANEL = "meal-planner"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up what stays for as long as Home Assistant runs."""
    async_setup_services(hass)
    websocket_api.async_register_command(hass, ws_subscribe)
    hass.http.register_view(ImageView())
    hass.http.register_view(UploadView())
    version = str((await async_get_integration(hass, DOMAIN)).version)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/meal_planner_app/{version}", str(Path(__file__).parent / "frontend"), True)]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PlannerEntry) -> bool:
    """Load the recipes and add the page to the sidebar."""
    planner = Planner(hass, entry)
    await planner.load()
    entry.runtime_data = planner
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    version = str((await async_get_integration(hass, DOMAIN)).version)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL,
        webcomponent_name="meal-planner-panel",
        sidebar_title="Meals",
        sidebar_icon="mdi:silverware-fork-knife",
        module_url=f"/meal_planner_app/{version}/panel.js",
        require_admin=False,
    )
    entry.async_on_unload(entry.add_update_listener(_options_changed))
    return True


async def _options_changed(hass: HomeAssistant, entry: PlannerEntry) -> None:
    entry.runtime_data.notify()


async def async_unload_entry(hass: HomeAssistant, entry: PlannerEntry) -> bool:
    """Take the page out of the sidebar. The recipes stay."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        frontend.async_remove_panel(hass, PANEL)
    return unloaded


@websocket_api.websocket_command({vol.Required("type"): "meal_planner/subscribe"})
@websocket_api.async_response
async def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Send the page everything it shows, now and after every change."""
    planner = loaded(hass)

    @callback
    def send() -> None:
        today = dt_util.now().date()
        connection.send_event(
            msg["id"],
            {
                "today": today.isoformat(),
                "recipes": planner.search(),
                "plan": planner.planned(today - timedelta(days=90), today + timedelta(days=366)),
                "servings": planner.servings,
                "voters": planner.voters,
                "vote_week": vote_week().isoformat(),
                "votes": planner.votes,
                "results": {week: planner.result(date.fromisoformat(week)) for week in planner.votes},
                "list": planner.entry.options.get(CONF_LIST),
            },
        )

    connection.subscriptions[msg["id"]] = planner.listen(send)
    connection.send_result(msg["id"])
    send()


class ImageView(HomeAssistantView):
    """Recipe photos. An <img> cannot sign in, so like Home Assistant's own images the random id is the key."""

    url = "/api/meal_planner/image/{image}"
    name = "api:meal_planner:image"
    requires_auth = False

    async def get(self, request: web.Request, image: str) -> web.Response:
        """Send one photo."""
        if not re.fullmatch(r"[0-9a-f]{32}", image):
            raise web.HTTPNotFound
        hass: HomeAssistant = request.app["hass"]
        path = Path(hass.config.path(DOMAIN, "images", image))
        try:
            body = await hass.async_add_executor_job(path.read_bytes)
        except OSError as err:
            raise web.HTTPNotFound from err
        return web.Response(
            body=body,
            content_type=image_type(body) or "application/octet-stream",
            headers={"Cache-Control": "private, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
        )


class UploadView(HomeAssistantView):
    """Take a photo for a recipe, only from people who are signed in."""

    url = "/api/meal_planner/recipe/{recipe}/image"
    name = "api:meal_planner:upload"

    async def post(self, request: web.Request, recipe: str) -> web.Response:
        """Store the photo in the body of the request."""
        body = bytearray()
        async for chunk in request.content.iter_chunked(65536):
            body += chunk
            if len(body) > MAX_IMAGE:
                return self.json_message("The photo is too big", 413)
        try:
            image = await loaded(request.app["hass"]).upload_image(recipe, bytes(body))
        except (ImportFailed, ServiceValidationError) as err:
            return self.json_message(str(err), 400)
        return self.json({"image": image})
