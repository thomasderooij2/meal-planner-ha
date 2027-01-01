"""The actions, from recipe to shopping list."""

from datetime import timedelta
from unittest.mock import patch

import pytest
import voluptuous as vol
from freezegun.api import FrozenDateTimeFactory
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

JPEG = b"\xff\xd8\xff\xe0photo"
FETCH = "custom_components.meal_planner.{}.fetch"


def today(add=0):
    return (dt_util.now().date() + timedelta(days=add)).isoformat()


async def add(act, name, *ingredients, servings=2, **more):
    return (await act("add_recipe", name=name, ingredients=list(ingredients), servings=servings, **more))["recipe"]


async def test_recipes(hass, act):
    recipe = await add(act, "Pasta", "500 g pasta", {"name": "ui", "quantity": 2, "unit": "stuks"}, tags=["Snel", "snel "])
    assert recipe["tags"] == ["snel"]
    assert recipe["ingredients"][1] == {"name": "ui", "quantity": 2, "unit": "", "note": ""}
    assert (await act("get_recipe", recipe="pasta"))["recipe"] == recipe
    with pytest.raises(ServiceValidationError, match="already"):
        await add(act, " PASTA", "x")
    await act("update_recipe", recipe=recipe["id"], notes="Lekker", total_time=20)
    found = (await act("get_recipe", recipe="Pasta"))["recipe"]
    assert (found["notes"], found["total_time"], len(found["ingredients"])) == ("Lekker", 20, 2)
    assert len((await act("get_recipes", ingredient="ui"))["recipes"]) == 1
    assert (await act("get_recipes", text="vis"))["recipes"] == []
    with pytest.raises(vol.Invalid):
        await act("update_recipe", recipe="Pasta", source_url="javascript:alert(1)")
    await act("delete_recipe", recipe="Pasta")
    with pytest.raises(ServiceValidationError):
        await act("get_recipe", recipe="Pasta")


async def test_import(hass, act, hass_client_no_auth):
    html = (
        '<script type="application/ld+json">{"@type":"Recipe","name":"Soep","recipeIngredient":["1 l water","3 wortels"],'
        '"image":"https://example.com/a.jpg"}</script>'
    )
    with patch(FETCH.format("importer"), return_value=(html.encode(), None)), patch(FETCH.format("planner"), return_value=(JPEG, None)):
        recipe = (await act("import_recipe", url="https://example.com/soep", tags="soep,snel"))["recipe"]
    assert recipe["source_url"] == "https://example.com/soep"
    assert recipe["tags"] == ["snel", "soep"]
    client = await hass_client_no_auth()
    answer = await client.get(f"/api/meal_planner/image/{recipe['image']}")
    assert (answer.status, answer.content_type, await answer.read()) == (200, "image/jpeg", JPEG)
    assert (await client.get("/api/meal_planner/image/..%2F..%2Fsecrets.yaml")).status in (400, 404)
    with patch(FETCH.format("planner"), return_value=(b"<svg>", None)):
        answer = await act("update_recipe", recipe="Soep", image_url="https://example.com/b.svg")
    assert "without the photo" in answer["warning"]
    assert answer["recipe"]["image"] == recipe["image"]
    await act("delete_recipe", recipe="Soep")
    assert (await client.get(f"/api/meal_planner/image/{recipe['image']}")).status == 404


async def test_price(hass, act, hass_storage):
    await add(act, "Stoofvlees", "1 kg runderriblap", servings=4, price=22)
    await add(act, "Soep", "1 l water")
    await act("plan_meal", date=today(), recipe="Stoofvlees", servings=2)
    await act("plan_meal", date=today(1), recipe="Stoofvlees", servings=3)
    await act("plan_meal", date=today(2), recipe="Soep")
    await act("plan_meal", date=today(3), title="Uit eten")
    plan = await act("get_plan")
    assert [meal["price"] for meal in plan["meals"]] == [11, 16.5, None, None]
    assert (plan["total_price"], plan["currency"], plan["no_price"]) == (27.5, hass.config.currency, ["Soep"])
    await act("update_recipe", recipe="Soep", price=0)
    assert (await act("get_plan"))["no_price"] == []
    await act("update_recipe", recipe="Stoofvlees", price=None)
    assert (await act("get_plan"))["total_price"] == 0
    with pytest.raises(vol.Invalid):
        await act("update_recipe", recipe="Soep", price=-1)
    # Recipes that were stored before there were prices.
    for recipe in hass_storage["meal_planner"]["data"]["recipes"].values():
        recipe.pop("price", None)
    entry = hass.config_entries.async_entries("meal_planner")[0]
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert [recipe["price"] for recipe in (await act("get_recipes"))["recipes"]] == [None, None]


async def test_upload(hass, act, hass_client, hass_client_no_auth):
    recipe = await add(act, "Stoofvlees", "1 kg runderriblap")
    url = f"/api/meal_planner/recipe/{recipe['id']}/image"
    client = await hass_client()
    assert (await client.post(url, data=JPEG)).status == 200
    image = (await act("get_recipe", recipe="Stoofvlees"))["recipe"]["image"]
    assert await (await client.get(f"/api/meal_planner/image/{image}")).read() == JPEG
    assert (await client.post(url, data=b"<svg>")).status == 400
    assert (await client.post(url.replace(recipe["id"], "none"), data=JPEG)).status == 400
    assert (await client.post(url, data=JPEG + bytes(8_000_000))).status == 413
    assert (await (await hass_client_no_auth()).post(url, data=JPEG)).status == 401
    assert (await act("get_recipe", recipe="Stoofvlees"))["recipe"]["image"] == image


async def test_shopping(hass, act, on_list):
    await hass.services.async_call("todo", "add_item", {"entity_id": "todo.shopping_list", "item": "Zeep (AH)"}, blocking=True)
    await hass.services.async_call("todo", "add_item", {"entity_id": "todo.shopping_list", "item": "Room"}, blocking=True)
    await add(act, "Pasta", "300 g pasta", "1 ui", "zout", "room")
    await add(act, "Soep", "3 Ui", "1 l bouillon", servings=4)
    await act("plan_meal", date=today(), recipe="Pasta", servings=4)
    soup = (await act("plan_meal", date=today(1), recipe="Soep"))["meal"]
    await act("plan_meal", date=today(2), title="Uit eten")
    await act("plan_meal", date=today(9), recipe="Pasta")

    items = {item["name"]: item for item in (await act("get_groceries"))["items"]}
    assert items["ui"]["text"] == "Ui (4)"  # 2 and 1.5, rounded up
    assert items["ui"]["recipes"] == ["Pasta", "Soep"]
    assert items["zout"]["pantry"]

    answer = await act("add_groceries", exclude=["bouillon"])
    assert answer["added"] == ["Pasta (600 g)", "Ui (4)"]
    assert answer["skipped"] == ["Bouillon (500 ml)", "Zout"]
    assert await on_list() == ["Zeep (AH)", "Room", "Pasta (600 g)", "Ui (4)"]

    assert (await act("add_groceries"))["added"] == []  # not twice

    await act("update_planned_meal", entry_id=soup["id"], servings=4)  # two more people
    assert (await act("add_groceries"))["added"] == ["Bouillon (500 ml)", "Ui (6)"]
    assert await on_list() == ["Zeep (AH)", "Room", "Pasta (600 g)", "Ui (6)", "Bouillon (500 ml)"]

    answer = await act("add_groceries", include_added=True, only=["zout"])
    assert answer["added"] == ["Zout"]
    with pytest.raises(ServiceValidationError, match="not available"):
        await act("add_groceries", list="todo.none")


async def test_plan_and_entities(hass, act, freezer: FrozenDateTimeFactory):
    freezer.move_to("2027-01-04 12:00:00+01:00")
    await add(act, "Pasta", "300 g pasta")
    await act("plan_meal", date=today(), recipe="Pasta")
    await act("plan_meal", date=today(), title="Brood", meal="lunch")
    await act("plan_meal", date=today(1), title="Restjes")
    sensor = "sensor.dinner_today"
    ids = [state.entity_id for state in hass.states.async_all(("sensor", "calendar"))]
    assert hass.states.get(sensor), ids
    assert hass.states.get(sensor).state == "Pasta"
    calendar = next(i for i in ids if i.startswith("calendar."))
    assert hass.states.get(calendar).attributes["message"] == "Pasta"
    events = await hass.services.async_call(
        "calendar", "get_events", {"entity_id": calendar, "start_date_time": "2027-01-04 00:00:00", "end_date_time": "2027-01-06 00:00:00"}, blocking=True, return_response=True
    )
    assert [e["summary"] for e in events[calendar]["events"]] == ["Lunch: Brood", "Pasta", "Restjes"]

    freezer.move_to("2027-01-05 00:00:00+01:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "Restjes"

    await act("plan_meal", date=today(), title="Pizza", replace=True)
    assert hass.states.get(sensor).state == "Pizza"
    await act("delete_recipe", recipe="Pasta")
    meals = (await act("get_plan", start_date="2027-01-04"))["meals"]
    assert [m["title"] for m in meals] == ["Brood", "Pasta", "Pizza"]
    await act("remove_planned_meal", False, entry_id=meals[2]["id"])
    assert hass.states.get(sensor).state == "unknown"
    for wrong in ({}, {"title": "a", "recipe": "b"}):
        with pytest.raises(ServiceValidationError):
            await act("plan_meal", date=today(), **wrong)


async def test_page_and_reload(hass, act, entry, hass_ws_client, hass_read_only_access_token):
    await add(act, "Pasta", "300 g pasta")
    client = await hass_ws_client(hass, hass_read_only_access_token)  # not an administrator
    await client.send_json_auto_id({"type": "meal_planner/subscribe"})
    assert (await client.receive_json())["success"]
    assert [r["name"] for r in (await client.receive_json())["event"]["recipes"]] == ["Pasta"]
    await act("plan_meal", date=today(), recipe="Pasta")
    assert len((await client.receive_json())["event"]["plan"]) == 1

    hass.states.async_set("person.anna", "home", {"friendly_name": "Anna", "user_id": "abc"})
    week = (await act("vote", person="Anna", recipes=["Pasta"]))["week"]
    event = (await client.receive_json())["event"]
    assert event["vote_week"] == week
    assert event["voters"] == [{"id": "person.anna", "name": "Anna", "user_id": "abc"}]
    assert len(event["votes"][week]["person.anna"]["recipes"]) == 1
    assert event["results"][week]["recipes"][0]["by"] == ["Anna"]

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], {"shopping_list": "todo.shopping_list", "servings": 5, "pantry": ["pasta"]})
    assert (await client.receive_json())["event"]["servings"] == 5
    assert (await act("add_groceries"))["added"] == []

    assert await hass.config_entries.async_reload(entry.entry_id)
    assert len((await act("get_recipes"))["recipes"]) == 1
    assert len((await act("get_plan"))["meals"]) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError, match="not set up"):
        await act("get_recipes")


async def test_setup_form(hass):
    form = await hass.config_entries.flow.async_init("meal_planner", context={"source": "user"})
    assert form["type"] is FlowResultType.FORM
    done = await hass.config_entries.flow.async_configure(form["flow_id"], {"shopping_list": "todo.x", "servings": 4})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert done["options"]["servings"] == 4


async def test_votes(hass, act, entry, freezer: FrozenDateTimeFactory):
    freezer.move_to("2027-01-03 10:00:00+01:00")  # a Sunday
    for name in ("Anna", "Bram"):
        hass.states.async_set(f"person.{name.lower()}", "home", {"friendly_name": name, "user_id": None})
    for name in ("Pasta", "Soep", "Curry"):
        await add(act, name, "1 ui")
    await act("plan_meal", date="2026-12-30", recipe="Curry")
    await act("plan_meal", date="2027-01-05", title="Restjes")

    await act("vote", person="person.anna", recipes=["Pasta", "Curry"], away=["2027-01-04", "2027-01-06"])
    result = await act("vote", person="bram", recipes=["Soep", "Curry"], away="2027-01-06")
    assert result["week"] == "2027-01-04"
    assert result["missing"] == []
    assert [(r["name"], r["votes"]) for r in result["recipes"]] == [("Curry", 2), ("Pasta", 1), ("Soep", 1)]
    assert [d["away"] for d in result["days"][:3]] == [["Anna"], [], ["Anna", "Bram"]]
    assert result["days"][2]["nobody_home"]

    result = await act("vote", person="Bram", recipes=["Soep"])  # changed their mind
    assert [r["name"] for r in result["recipes"]] == ["Pasta", "Soep", "Curry"]  # Curry was eaten last week
    await act("vote", person="Bram", recipes=["Soep"], away=["2027-01-06"])

    plan = await act("plan_votes")
    assert [(m["date"], m["title"], m["servings"]) for m in plan["added"]] == [
        ("2027-01-04", "Pasta", 1),
        ("2027-01-07", "Soep", 2),
        ("2027-01-08", "Curry", 2),
    ]
    assert plan["days_without_dinner"] == ["2027-01-09", "2027-01-10"]
    assert (await act("plan_votes"))["added"] == []

    for wrong in ({"person": "Kees"}, {"person": "Anna", "away": ["2027-01-20"]}, {"person": "Anna", "recipes": ["Vis"]}):
        with pytest.raises(ServiceValidationError):
            await act("vote", **wrong)
    await act("delete_recipe", recipe="Soep")
    assert {r["name"] for r in (await act("get_votes"))["recipes"]} == {"Curry", "Pasta"}
    hass.config_entries.async_update_entry(entry, options={**entry.options, "voters": ["person.anna"]})
    assert (await act("get_votes"))["answered"] == ["Anna"]
    freezer.move_to("2027-01-06 23:00:00+01:00")  # Wednesday: still this week
    assert (await act("get_votes"))["week"] == "2027-01-04"
    freezer.move_to("2027-01-07 01:00:00+01:00")
    assert await act("get_votes") | {"days": 0} == {
        "week": "2027-01-11", "answered": [], "missing": ["Anna"], "missing_ids": ["person.anna"], "recipes": [], "days": 0
    }
