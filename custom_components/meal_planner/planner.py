"""The recipes and the week plan, kept in Home Assistant's own storage."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import ingredients as ing
from .const import (
    CONF_LIST,
    CONF_PANTRY,
    CONF_SERVINGS,
    CONF_VOTERS,
    DEFAULT_PANTRY,
    DEFAULT_SERVINGS,
    DOMAIN,
    MEALS,
)
from .importer import MAX_IMAGE, ImportFailed, fetch, image_type

type PlannerEntry = ConfigEntry[Planner]


def monday(day: date) -> date:
    """Return the first day of the week that day is in."""
    return day - timedelta(days=day.weekday())


def vote_week() -> date:
    """Return the week to vote for: this week until Wednesday, after that the next one."""
    return monday(dt_util.now().date() + timedelta(days=4))


class Planner:
    """Everything Meal Planner knows, and the only place that changes it."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.recipes: dict[str, dict[str, Any]] = {}
        self.plan: dict[str, dict[str, Any]] = {}
        self.votes: dict[str, dict[str, dict[str, Any]]] = {}  # Monday, person, answers
        self.images = Path(hass.config.path(DOMAIN, "images"))
        self._store: Store[dict[str, Any]] = Store(hass, 1, DOMAIN)
        self._listeners: set[Callable[[], None]] = set()
        self._shopping = asyncio.Lock()

    async def load(self) -> None:
        """Read what was stored."""
        data = await self._store.async_load() or {}
        self.recipes = data.get("recipes", {})
        for recipe in self.recipes.values():
            recipe.setdefault("price", None)  # recipes from before 1.3
        self.plan = data.get("plan", {})
        self.votes = data.get("votes", {})

    async def _save(self) -> None:
        await self._store.async_save({"recipes": self.recipes, "plan": self.plan, "votes": self.votes})
        self.notify()

    @callback
    def listen(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call listener after every change."""
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def notify(self) -> None:
        """Tell the page and the entities that something changed."""
        for listener in list(self._listeners):
            listener()

    @property
    def servings(self) -> int:
        """How many people normally eat."""
        return int(self.entry.options.get(CONF_SERVINGS, DEFAULT_SERVINGS))

    @property
    def pantry(self) -> list[str]:
        """What is always at home."""
        return self.entry.options.get(CONF_PANTRY, DEFAULT_PANTRY)

    # Recipes

    def find(self, recipe: str) -> dict[str, Any]:
        """Find a recipe by id or by its full name."""
        if found := self.recipes.get(recipe):
            return found
        same = [r for r in self.recipes.values() if ing.key(r["name"]) == ing.key(recipe)]
        if len(same) == 1:
            return same[0]
        raise ServiceValidationError(
            f"More than one recipe is called '{recipe}'; use the recipe id" if same else f"There is no recipe '{recipe}'"
        )

    def search(self, text: str = "", tag: str = "", ingredient: str = "") -> list[dict[str, Any]]:
        """Find recipes, sorted by name."""
        words = ing.key(text).split()
        out = []
        for recipe in self.recipes.values():
            names = [ing.key(item["name"]) for item in recipe["ingredients"]]
            hay = " ".join([ing.key(recipe["name"]), ing.key(recipe["description"]), *recipe["tags"], *names])
            if (
                all(word in hay for word in words)
                and (not tag or ing.key(tag) in recipe["tags"])
                and (not ingredient or any(ing.key(ingredient) in name for name in names))
            ):
                out.append(recipe)
        return sorted(out, key=lambda recipe: ing.key(recipe["name"]))

    async def add_recipe(self, data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        """Store a new recipe. Also returns what went wrong with the photo, if anything."""
        name = " ".join(data["name"].split())
        if any(ing.key(recipe["name"]) == ing.key(name) for recipe in self.recipes.values()):
            raise ServiceValidationError(f"There already is a recipe called '{name}'. Change it, or use another name")
        recipe = {
            "id": uuid4().hex,
            "name": name,
            "description": "",
            "servings": self.servings,
            "total_time": None,
            "price": None,
            "tags": [],
            "ingredients": [],
            "steps": [],
            "source_url": None,
            "notes": "",
            "favorite": False,
            "image": None,
            "created": dt_util.utcnow().isoformat(),
        }
        problem = await self._fill(recipe, data)
        self.recipes[recipe["id"]] = recipe
        await self._save()
        return recipe, problem

    async def update_recipe(self, recipe_id: str, data: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
        """Change the given fields of a recipe."""
        recipe = self.find(recipe_id)
        if "name" in data and any(
            ing.key(other["name"]) == ing.key(data["name"]) and other is not recipe for other in self.recipes.values()
        ):
            raise ServiceValidationError(f"There already is a recipe called '{data['name']}'")
        problem = await self._fill(recipe, data)
        await self._save()
        return recipe, problem

    async def _fill(self, recipe: dict[str, Any], data: dict[str, Any]) -> str | None:
        for field in ("description", "servings", "total_time", "price", "steps", "source_url", "notes", "favorite"):
            if field in data:
                recipe[field] = data[field]
        if "name" in data:
            recipe["name"] = " ".join(data["name"].split())
        if "tags" in data:
            recipe["tags"] = sorted({ing.key(tag) for tag in data["tags"] if tag.strip()})
        if "ingredients" in data:
            recipe["ingredients"] = [ing.clean(item) for item in data["ingredients"]]
        if "image_url" not in data:
            return None
        if not data["image_url"]:
            await self._drop_image(recipe)
            return None
        try:
            body, _ = await fetch(self.hass, data["image_url"], MAX_IMAGE)
            await self._set_image(recipe, body)
        except ImportFailed as err:
            return f"Saved without the photo. {err}"
        return None

    async def _set_image(self, recipe: dict[str, Any], body: bytes) -> None:
        if not image_type(body):
            raise ImportFailed("The photo is not a JPEG, PNG, WebP or AVIF file")
        await self._drop_image(recipe)
        image = uuid4().hex
        await self.hass.async_add_executor_job(self._write_image, image, body)
        recipe["image"] = image

    async def upload_image(self, recipe_id: str, body: bytes) -> str:
        """Use a photo from someone's own phone or computer."""
        recipe = self.find(recipe_id)
        await self._set_image(recipe, body)
        await self._save()
        return recipe["image"]

    def _write_image(self, image: str, body: bytes) -> None:
        self.images.mkdir(parents=True, exist_ok=True)
        (self.images / image).write_bytes(body)

    async def _drop_image(self, recipe: dict[str, Any]) -> None:
        if recipe["image"]:
            path = self.images / recipe["image"]
            await self.hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
            recipe["image"] = None

    async def delete_recipe(self, recipe_id: str) -> dict[str, Any]:
        """Delete a recipe. Days it was planned on keep its name."""
        recipe = self.find(recipe_id)
        del self.recipes[recipe["id"]]
        for entry in self.plan.values():
            if entry["recipe_id"] == recipe["id"]:
                entry.update(recipe_id=None, title=recipe["name"])
        for answers in self.votes.values():
            for answer in answers.values():
                answer["recipes"] = [voted for voted in answer["recipes"] if voted != recipe["id"]]
        await self._drop_image(recipe)
        await self._save()
        return recipe

    # The plan

    def title(self, entry: dict[str, Any]) -> str:
        """What is for dinner."""
        recipe = self.recipes.get(entry["recipe_id"] or "")
        return recipe["name"] if recipe else entry["title"]

    def price(self, entry: dict[str, Any]) -> float | None:
        """Estimate what a planned meal costs for the people who eat."""
        recipe = self.recipes.get(entry["recipe_id"] or "")
        if not recipe or recipe["price"] is None:
            return None
        return round(recipe["price"] * entry["servings"] / recipe["servings"], 2)

    def planned(self, start: date, end: date) -> list[dict[str, Any]]:
        """Return the meals from start up to and including end, in order."""
        first, last = start.isoformat(), end.isoformat()
        return sorted(
            (entry for entry in self.plan.values() if first <= entry["date"] <= last),
            key=lambda entry: (entry["date"], MEALS.index(entry["meal"])),
        )

    async def plan_meal(
        self, day: date, meal: str, recipe: str | None, title: str | None, servings: float | None, note: str, replace: bool
    ) -> dict[str, Any]:
        """Put a recipe, or just a few words, on a day."""
        if bool(recipe) == bool(title):
            raise ServiceValidationError("Give a recipe or a title, and not both")
        entry = {
            "id": uuid4().hex,
            "date": day.isoformat(),
            "meal": meal,
            "recipe_id": self.find(recipe)["id"] if recipe else None,
            "title": title or "",
            "servings": servings or self.servings,
            "note": note,
            "shopped_servings": 0,
        }
        if replace:
            for old in self.planned(day, day):
                if old["meal"] == meal:
                    del self.plan[old["id"]]
        self.plan[entry["id"]] = entry
        await self._save()
        return entry

    def _entry(self, entry_id: str) -> dict[str, Any]:
        if entry_id not in self.plan:
            raise ServiceValidationError(f"There is no planned meal '{entry_id}'")
        return self.plan[entry_id]

    async def update_meal(self, entry_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Move a planned meal, or change it."""
        entry = self._entry(entry_id)
        if "date" in data:
            entry["date"] = data["date"].isoformat()
        entry.update({field: data[field] for field in ("meal", "servings", "note") if field in data})
        await self._save()
        return entry

    async def remove_meal(self, entry_id: str) -> None:
        """Take a meal off the plan."""
        del self.plan[self._entry(entry_id)["id"]]
        await self._save()

    # Votes

    @property
    def voters(self) -> list[dict[str, Any]]:
        """Return who has a say: the people from the options, or else everybody."""
        chosen = self.entry.options.get(CONF_VOTERS)
        return [
            {"id": state.entity_id, "name": state.name, "user_id": state.attributes.get("user_id")}
            for state in sorted(self.hass.states.async_all("person"), key=lambda state: state.name)
            if not chosen or state.entity_id in chosen
        ]

    def _voter(self, person: str) -> str:
        for voter in self.voters:
            if person == voter["id"] or ing.key(person) == ing.key(voter["name"]):
                return voter["id"]
        raise ServiceValidationError(f"'{person}' is not one of the people who vote")

    async def vote(self, person: str, week: date, recipes: list[str], away: list[date]) -> None:
        """Store someone's answers for a week, in place of earlier ones."""
        voter = self._voter(person)
        start = monday(week)
        if any(monday(day) != start for day in away):
            raise ServiceValidationError("The days away are not all in the week of the vote")
        answer = {
            "recipes": list(dict.fromkeys(self.find(recipe)["id"] for recipe in recipes)),
            "away": sorted({day.isoformat() for day in away}),
        }
        oldest = (dt_util.now().date() - timedelta(days=90)).isoformat()
        self.votes = {week: answers for week, answers in self.votes.items() if week >= oldest}
        self.votes.setdefault(start.isoformat(), {})[voter] = answer
        await self._save()

    def result(self, week: date) -> dict[str, Any]:
        """Count the votes of a week, and who eats at home. No answer yet counts as at home."""
        start = monday(week)
        answers = self.votes.get(start.isoformat(), {})
        voters = self.voters
        voted = [(voter["name"], answers[voter["id"]]) for voter in voters if voter["id"] in answers]
        likes: dict[str, list[str]] = {}
        for name, answer in voted:
            for recipe in answer["recipes"]:
                likes.setdefault(recipe, []).append(name)
        # Equal votes: first what was not on the table for the longest time.
        last = {entry["recipe_id"]: entry["date"] for entry in sorted(self.plan.values(), key=lambda entry: entry["date"])}
        ranking = sorted(
            likes, key=lambda recipe: (-len(likes[recipe]), last.get(recipe, ""), ing.key(self.recipes[recipe]["name"]))
        )
        days = []
        for number in range(7):
            day = (start + timedelta(days=number)).isoformat()
            away = [name for name, answer in voted if day in answer["away"]]
            days.append({"date": day, "away": away, "nobody_home": bool(voters) and len(away) == len(voters)})
        return {
            "week": start.isoformat(),
            "answered": [name for name, _ in voted],
            "missing": [voter["name"] for voter in voters if voter["id"] not in answers],
            "missing_ids": [voter["id"] for voter in voters if voter["id"] not in answers],
            "recipes": [{"id": r, "name": self.recipes[r]["name"], "votes": len(likes[r]), "by": likes[r]} for r in ranking],
            "days": days,
        }

    async def plan_votes(self, week: date) -> dict[str, Any]:
        """Put the winners on the days that somebody is home and no dinner is planned."""
        result = self.result(week)
        start = monday(week)
        planned = self.planned(start, start + timedelta(days=6))
        taken = {entry["date"] for entry in planned if entry["meal"] == "dinner"}
        used = {entry["recipe_id"] for entry in planned}
        winners = iter([recipe["id"] for recipe in result["recipes"] if recipe["id"] not in used])
        added, without = [], []
        for day in result["days"]:
            if day["date"] < dt_util.now().date().isoformat() or day["date"] in taken or day["nobody_home"]:
                continue
            if (recipe := next(winners, None)) is None:
                without.append(day["date"])
                continue
            entry = {
                "id": uuid4().hex,
                "date": day["date"],
                "meal": "dinner",
                "recipe_id": recipe,
                "title": "",
                "servings": max(1, self.servings - len(day["away"])),
                "note": "",
                "shopped_servings": 0,
            }
            self.plan[entry["id"]] = entry
            added.append(entry)
        if added:
            await self._save()
        return {"added": added, "days_without_dinner": without}

    # Shopping

    def needed(self, start: date, end: date, again: bool = False) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Add up what the planned meals need, leaving out what was put on the list before."""
        found: dict[str, dict[str, Any]] = {}
        entries = []
        for entry in self.planned(start, end):
            recipe = self.recipes.get(entry["recipe_id"] or "")
            people = entry["servings"] - (0 if again else entry["shopped_servings"])
            if not recipe or people <= 0:
                continue
            entries.append(entry)
            for item in recipe["ingredients"]:
                line = found.setdefault(
                    ing.key(item["name"]),
                    {
                        "name": item["name"],
                        "amounts": {},
                        "recipes": [],
                        "pantry": ing.in_pantry(item["name"], self.pantry),
                    },
                )
                if item["quantity"] is not None:
                    ing.add_amount(line["amounts"], item["quantity"] * people / recipe["servings"], item["unit"])
                if recipe["name"] not in line["recipes"]:
                    line["recipes"].append(recipe["name"])
        for line in found.values():
            line["text"] = ing.item_text(line["name"], line["amounts"])
        return sorted(found.values(), key=lambda line: ing.key(line["name"])), entries

    async def shop(
        self,
        start: date,
        end: date,
        context: Context,
        target: str | None = None,
        only: list[str] | None = None,
        exclude: list[str] | None = None,
        again: bool = False,
    ) -> dict[str, Any]:
        """Put what is needed on the shopping list."""
        target = target or self.entry.options.get(CONF_LIST) or ""
        state = self.hass.states.get(target)
        if not target.startswith("todo.") or state is None or state.state == "unavailable":
            raise ServiceValidationError(f"The shopping list '{target}' is not available")

        async def call(service: str, **data: Any) -> Any:
            return await self.hass.services.async_call(
                "todo",
                service,
                {"entity_id": target, **data},
                blocking=True,
                context=context,
                return_response=service == "get_items",
            )

        async with self._shopping:
            lines, entries = self.needed(start, end, again)
            skip = {ing.key(name) for name in exclude or []}
            wanted = {ing.key(name) for name in only} if only is not None else None
            chosen, skipped = [], []
            for line in lines:
                name = ing.key(line["name"])
                use = name in wanted if wanted is not None else not line["pantry"] and name not in skip
                (chosen if use else skipped).append(line)

            # A line we wrote before gets the new total; what somebody typed by hand stays as it is.
            on_list: dict[str, tuple[str, dict[str, float]]] = {}
            answer = await call("get_items", status=["needs_action"])
            for item in answer.get(target, {}).get("items", []):
                if read := ing.read_item(item["summary"]):
                    on_list[ing.key(read[0])] = (item.get("uid") or item["summary"], read[1])
            before = [(entry, entry["servings"]) for entry in entries]
            added = []
            for line in chosen:
                there = on_list.get(ing.key(line["name"]))
                if there and not line["amounts"]:
                    continue
                if there and there[1]:
                    total = dict(there[1])
                    for unit, value in line["amounts"].items():
                        total[unit] = total.get(unit, 0) + value
                    text = ing.item_text(line["name"], total)
                    await call("update_item", item=there[0], rename=text)
                else:
                    text = line["text"]
                    await call("add_item", item=text)
                added.append(text)
            for entry, servings in before:
                entry["shopped_servings"] = max(servings, entry["shopped_servings"])
            await self._save()
        return {"list": target, "added": added, "skipped": [line["text"] for line in skipped]}

