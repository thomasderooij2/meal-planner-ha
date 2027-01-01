"""Get a recipe from a web page, and its photo.

Most recipe sites describe the recipe in the page for search engines (schema.org JSON-LD).
That is what we read. Pages without it are for a person, or for Claude, to read.
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
from html import unescape
from html.parser import HTMLParser
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from yarl import URL

MAX_PAGE = 5_000_000
MAX_IMAGE = 8_000_000
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; HomeAssistant-MealPlanner/1.0)",
    "Accept-Language": "nl,en;q=0.8",
}


class ImportFailed(Exception):
    """The page or photo could not be used. The message is for the person asking."""


async def _public(hass: HomeAssistant, url: URL) -> None:
    """Only go to the internet, never to devices at home."""
    if url.scheme not in ("http", "https") or not url.host:
        raise ImportFailed("That is not a web address")
    try:
        found = await hass.async_add_executor_job(socket.getaddrinfo, url.host, None)
    except OSError as err:
        raise ImportFailed(f"Could not find {url.host}") from err
    if any(not ipaddress.ip_address(info[4][0].split("%")[0]).is_global for info in found):
        raise ImportFailed("That address is not on the internet")


async def fetch(hass: HomeAssistant, address: str, limit: int) -> tuple[bytes, str | None]:
    """Download at most limit bytes, checking every redirect."""
    session = async_get_clientsession(hass)
    try:
        url = URL(address.strip())
        for _ in range(6):
            await _public(hass, url)
            async with session.get(
                url, headers=HEADERS, allow_redirects=False, timeout=aiohttp.ClientTimeout(total=20)
            ) as response:
                if response.status in (301, 302, 303, 307, 308) and "location" in response.headers:
                    url = url.join(URL(response.headers["location"]))
                    continue
                if response.status != 200:
                    raise ImportFailed(f"{url.host} answered with error {response.status}")
                body = bytearray()
                async for chunk in response.content.iter_chunked(65536):
                    body += chunk
                    if len(body) > limit:
                        raise ImportFailed(f"The file at {url.host} is too big")
                return bytes(body), response.charset
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise ImportFailed(f"Could not read {address}: {err or type(err).__name__}") from err
    raise ImportFailed("The address keeps redirecting")


def image_type(data: bytes) -> str | None:
    """Look at the bytes, not at what the site says they are."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:12] in (b"ftypavif", b"ftypavis"):
        return "image/avif"
    return None


class _Scripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[str] = []
        self._inside = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        kind = (dict(attrs).get("type") or "").lower()
        self._inside = tag == "script" and kind.startswith("application/ld+json")
        if self._inside:
            self.found.append("")

    def handle_endtag(self, tag: str) -> None:
        self._inside = False

    def handle_data(self, data: str) -> None:
        if self._inside:
            self.found[-1] += data


def _find_recipe(node: Any) -> dict[str, Any] | None:
    if isinstance(node, dict):
        kind = node.get("@type")
        kinds = kind if isinstance(kind, list) else [kind]
        if any(str(k).rsplit("/", 1)[-1] == "Recipe" for k in kinds):
            return node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            if isinstance(child, (dict, list)) and (found := _find_recipe(child)):
                return found
    return None


def _text(value: Any) -> str:
    if isinstance(value, list):
        value = value[0] if value else ""
    if isinstance(value, dict):
        value = value.get("name") or value.get("text") or value.get("@value") or ""
    if value is None:
        return ""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", unescape(str(value)))).split())


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [] if value is None else [value]


def _steps(value: Any) -> list[str]:
    out: list[str] = []
    for item in _list(value):
        if isinstance(item, dict) and item.get("itemListElement"):
            out += _steps(item["itemListElement"])
        elif isinstance(item, dict):
            out.append(_text(item.get("text") or item.get("name")))
        else:
            parts = re.split(r"\r?\n|<br\s*/?>|</p>|</li>", unescape(str(item)))
            out += [_text(part) for part in parts]
    return [step for step in out if step]


def _minutes(value: Any) -> int | None:
    match = re.fullmatch(
        r"P(?:(\d+)D)?(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:[\d.]+S)?)?", _text(value).upper()
    )
    if not match:
        return None
    days, hours, minutes = (float(part or 0) for part in match.groups())
    return round(days * 1440 + hours * 60 + minutes) or None


def _image(value: Any) -> str | None:
    for item in _list(value):
        if isinstance(item, dict):
            item = item.get("url") or item.get("contentUrl")
            item = item[0] if isinstance(item, list) and item else item
        if isinstance(item, str) and item:
            return unescape(item)
    return None


def read_page(html: str, address: str) -> dict[str, Any]:
    """Take the recipe out of a page."""
    scripts = _Scripts()
    scripts.feed(html)
    recipe = None
    for script in scripts.found:
        try:
            recipe = recipe or _find_recipe(json.loads(script.strip().rstrip(";"), strict=False))
        except (ValueError, RecursionError):
            continue
    ingredients = [] if recipe is None else [
        text for line in _list(recipe.get("recipeIngredient") or recipe.get("ingredients")) if (text := _text(line))
    ]  # fmt: skip
    if recipe is None or not ingredients or not _text(recipe.get("name")):
        raise ImportFailed(
            "This page has no recipe data that Home Assistant can read. Read the page and use "
            "meal_planner.add_recipe with the name, ingredients, steps and source_url instead"
        )
    out: dict[str, Any] = {
        "name": _text(recipe["name"]),
        "description": _text(recipe.get("description")),
        "ingredients": ingredients,
        "steps": _steps(recipe.get("recipeInstructions")),
        "source_url": address,
    }
    for amount in _list(recipe.get("recipeYield")):
        if (number := re.search(r"\d+", _text(amount))) and 0 < int(number[0]) <= 100:
            out["servings"] = int(number[0])
            break
    total = _minutes(recipe.get("totalTime")) or (
        (_minutes(recipe.get("prepTime")) or 0) + (_minutes(recipe.get("cookTime")) or 0)
    )
    if total:
        out["total_time"] = total
    if image := _image(recipe.get("image")):
        try:
            out["image_url"] = str(URL(address).join(URL(image)))
        except ValueError:
            pass
    return out


async def import_recipe(hass: HomeAssistant, address: str) -> dict[str, Any]:
    """Read the recipe on a page."""
    body, charset = await fetch(hass, address, MAX_PAGE)
    try:
        html = body.decode(charset or "utf-8", "replace")
    except LookupError:
        html = body.decode("utf-8", "replace")
    return await hass.async_add_executor_job(read_page, html, address.strip())
