import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    return


@pytest.fixture(autouse=True)
def _config(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)  # photos are real files


@pytest.fixture
async def entry(hass):
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    shopping = MockConfigEntry(domain="shopping_list")
    shopping.add_to_hass(hass)
    assert await hass.config_entries.async_setup(shopping.entry_id)
    entry = MockConfigEntry(domain="meal_planner", title="Meal Planner", options={"shopping_list": "todo.shopping_list", "servings": 2})
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "meal_planner", {})
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def act(hass, entry):
    async def run(action, answer=True, **data):
        return await hass.services.async_call("meal_planner", action, data, blocking=True, return_response=answer)

    return run


@pytest.fixture
def on_list(hass):
    async def read():
        found = await hass.services.async_call("todo", "get_items", {"entity_id": "todo.shopping_list"}, blocking=True, return_response=True)
        return [item["summary"] for item in found["todo.shopping_list"]["items"]]

    return read
