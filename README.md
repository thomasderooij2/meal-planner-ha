# Meal Planner for Home Assistant

Recipes, a week plan and the groceries for it. Everything is stored in Home Assistant, photos included, and is part of its backups.

- **Week**: put recipes, or just a few words such as "Leftovers", on a day.
- **Recipes**: import from a link or type them in, with a photo from a link or your phone. Amounts scale with the number of people.
- **Price**: give a recipe an estimated price, and the week shows what it costs for the people who eat.
- **Groceries**: adds up the ingredients of the planned meals, lets you untick what you have, and puts the rest on any Home Assistant to-do list. Meals that were added before are not added twice.
- **Vote**: everybody says which days they eat at home and which recipes they like. One button plans the winners.
- **Claude**: everything the page does is also an action that Claude can use through a Home Assistant connection.

## Install

1. In the Marketplace (HACS on older versions), add this repository as a custom repository of the type *Integration*, and download it.
2. Restart Home Assistant.
3. Go to **Settings > Devices & services > Add integration > Meal Planner**. Choose the shopping list, the number of people and what you always have at home.

**Meals** is now in the sidebar. There is also a calendar with the plan and a sensor with today's dinner.

## With Claude

Claude needs a connection to Home Assistant that can run actions, such as [HA-MCP](https://github.com/homeassistant-ai/ha-mcp). Then ask things like:

- "Add this recipe to my meal planner: https://…"
- "Add my mother's pea soup: split peas, smoked sausage, celeriac… for 6 people."
- "Plan dinner for next week. Two days vegetarian, something quick on Wednesday."
- "Put the groceries for this week on the shopping list. We still have onions."

| Action | What it does |
|---|---|
| `meal_planner.import_recipe` | Reads the recipe on a web page and saves it |
| `meal_planner.add_recipe` | Saves a recipe from its parts |
| `meal_planner.update_recipe`, `delete_recipe` | Changes or deletes a recipe |
| `meal_planner.get_recipes`, `get_recipe` | Finds recipes |
| `meal_planner.plan_meal`, `update_planned_meal`, `remove_planned_meal` | Changes the plan |
| `meal_planner.get_plan` | Returns the plan |
| `meal_planner.vote`, `get_votes`, `plan_votes` | Votes, shows the result, and plans the winners |
| `meal_planner.get_groceries` | Shows what the plan needs |
| `meal_planner.add_groceries` | Puts that on the shopping list |

Importing works for pages with schema.org recipe data, which most recipe sites have. Some sites refuse automatic visitors. In that case Claude can read the page itself and save the recipe with `add_recipe`.

## Voting every week

The page opens on the vote at `/meal-planner/vote`, so an automation can send everybody there:

```yaml
triggers:
  - trigger: time
    at: "10:00:00"
    weekday: sun
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: What do we eat next week?
      message: Vote for recipes and say which days you eat at home.
      data:
        url: /meal-planner/vote # iPhone
        clickAction: /meal-planner/vote # Android
```

Until Wednesday the vote is about the current week, after that about the next one. Somebody who has not answered counts as at home.

## Good to know

- Equal ingredient names are added up, so use the same name everywhere: "ui" and "uien" are two products.
- Removing a meal from the plan does not take its groceries off the shopping list.
- Recipes are in `.storage/meal_planner`, photos in `meal_planner/images` in the configuration folder.

## Development

```
pip install pytest-homeassistant-custom-component
pytest
```
