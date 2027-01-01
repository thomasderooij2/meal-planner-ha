"""Reading ingredient lines and web pages."""

import json

import pytest

from custom_components.meal_planner import ingredients as ing
from custom_components.meal_planner.importer import (
    ImportFailed,
    fetch,
    image_type,
    read_page,
)


@pytest.mark.parametrize(
    ("line", "quantity", "unit", "name", "note"),
    [
        ("500 g gehakt", 500, "g", "gehakt", ""),
        ("500gr. rundergehakt", 500, "g", "rundergehakt", ""),
        ("1 ui, gesnipperd", 1, "", "ui", "gesnipperd"),
        ("2 tenen knoflook (geperst)", 2, "teen", "knoflook", "geperst"),
        ("1½ el olijfolie", 1.5, "el", "olijfolie", ""),
        ("½ komkommer", 0.5, "", "komkommer", ""),
        ("1 1/2 cups of flour", 1.5, "cup", "flour", ""),
        ("3/4 l melk", 0.75, "l", "melk", ""),
        ("0,5 liter bouillon", 0.5, "l", "bouillon", ""),
        ("1.500 g aardappelen", 1500, "g", "aardappelen", ""),
        ("0.125 l cream", 0.125, "l", "cream", ""),
        ("2-3 wortels", 3, "", "wortels", ""),
        ("2 x 400 g tomatenblokjes", 800, "g", "tomatenblokjes", ""),
        ("1 blik (400 g) kikkererwten", 1, "blik", "kikkererwten", "400 g"),
        ("3 stuks paprika", 3, "", "paprika", ""),
        ("3 limoenen", 3, "", "limoenen", ""),
        ("snufje zout", 1, "snufje", "zout", ""),
        ("zout en peper", None, "", "zout en peper", ""),
        ("ca. 200 ml room", 200, "ml", "room", ""),
        ("7up", None, "", "7up", ""),
        ("- 2 eieren", 2, "", "eieren", ""),
        ("1/0 ui", 0, "", "ui", ""),
        ("400", None, "", "400", ""),
        ("1 l", None, "", "1 l", ""),
    ],
)
def test_parse(line, quantity, unit, name, note):
    found = ing.parse(line)
    assert found == {"name": name, "quantity": pytest.approx(quantity) if quantity else quantity, "unit": unit, "note": note}


def test_amounts():
    amounts = {}
    for quantity, unit in ((800, "g"), (0.4, "kg"), (2, "el"), (None, "")):
        ing.add_amount(amounts, quantity, unit)
    text = ing.item_text("bloem", amounts)
    assert text == "Bloem (1.2 kg + 2 el)"
    assert ing.read_item(text) == ("Bloem", {"g": 1200, "el": 2})
    assert ing.item_text("ei", {"": 2.67}) == "Ei (3)"
    assert ing.item_text("ei", {"": 1.5 / 0.5}) == "Ei (3)"
    assert ing.read_item("Zeep (AH)") is None
    assert ing.read_item("Koffiebonen") == ("Koffiebonen", {})


def test_pantry():
    assert ing.in_pantry("Peper en zout", ["zout", "peper"])
    assert not ing.in_pantry("zoute boter", ["zout"])


def page(recipe):
    return f'<html><script type="application/ld+json">{json.dumps(recipe)}</script></html>'


def test_read_page():
    found = read_page(
        "<script type='application/ld+json'>{broken</script>"
        + page(
            {
                "@graph": [
                    {"@type": "WebSite"},
                    {
                        "@type": ["Recipe", "NewsArticle"],
                        "name": "Pasta &amp; saus",
                        "recipeYield": ["4", "4 personen"],
                        "prepTime": "PT15M",
                        "cookTime": "PT1H",
                        "image": {"@type": "ImageObject", "url": ["/pasta.jpg"]},
                        "recipeIngredient": ["500 g pasta", " ", "1 ui"],
                        "recipeInstructions": [
                            {"@type": "HowToSection", "itemListElement": [{"@type": "HowToStep", "text": "<p>Kook.</p>"}]},
                            {"@type": "HowToStep", "text": "Eet."},
                        ],
                    },
                ]
            }
        ),
        "https://example.com/a/b",
    )
    assert found == {
        "name": "Pasta & saus",
        "description": "",
        "ingredients": ["500 g pasta", "1 ui"],
        "steps": ["Kook.", "Eet."],
        "source_url": "https://example.com/a/b",
        "servings": 4,
        "total_time": 75,
        "image_url": "https://example.com/pasta.jpg",
    }


def test_page_without_recipe():
    for html in ("<p>Hallo</p>", page({"@type": "Recipe", "name": "Leeg"}), page({"@type": "Article"})):
        with pytest.raises(ImportFailed, match="add_recipe"):
            read_page(html, "https://example.com")


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://192.168.1.1/", "http://[::1]/", "file:///etc/passwd", "http://localhost:8123/"])
async def test_only_the_internet(hass, url, socket_enabled):
    with pytest.raises(ImportFailed):
        await fetch(hass, url, 1000)


def test_image_type():
    assert image_type(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert image_type(b"<svg onload=alert(1)>") is None
