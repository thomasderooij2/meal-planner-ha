"""Read ingredient lines, and add amounts up. Understands Dutch and English units."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from typing import Any

FRACTIONS = {
    "¼": 0.25, "½": 0.5, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3,
    "⅛": 0.125, "⅜": 0.375, "⅝": 0.625, "⅞": 0.875, "⅕": 0.2,
}  # fmt: skip

# The unit as we keep it, followed by the other ways to write it. "" means: counted in pieces.
_UNITS = {
    "g": "gr gram grams gramme grammes",
    "kg": "kilo kilogram kilograms",
    "ml": "milliliter millilitre milliliters millilitres",
    "cl": "centiliter centilitre",
    "dl": "deciliter decilitre",
    "l": "liter litre liters litres",
    "el": "eetlepel eetlepels",
    "tl": "theelepel theelepels",
    "tbsp": "tbsps tablespoon tablespoons",
    "tsp": "tsps teaspoon teaspoons",
    "cup": "cups",
    "oz": "ounce ounces",
    "lb": "lbs pound pounds",
    "": "st stuk stuks piece pieces",
    "teen": "tenen teentje teentjes",
    "clove": "cloves",
    "blik": "blikken blikje blikjes",
    "can": "cans tin tins",
    "pak": "pakken pakje pakjes",
    "pack": "packs package packages",
    "zak": "zakken zakje zakjes",
    "bag": "bags",
    "pot": "potten potje potjes",
    "jar": "jars",
    "bos": "bossen bosje bosjes",
    "bunch": "bunches",
    "plak": "plakken plakje plakjes",
    "slice": "slices",
    "takje": "takjes tak takken",
    "sprig": "sprigs",
    "krop": "kroppen",
    "handje": "handjes hand handvol",
    "handful": "handfuls",
    "snufje": "snufjes snuf mespunt mespuntje",
    "pinch": "pinches",
    "scheutje": "scheutjes scheut",
    "dash": "dashes",
}
UNITS = {word: unit for unit, words in _UNITS.items() for word in (unit, *words.split()) if word}
TO_BASE = {"kg": ("g", 1000), "l": ("ml", 1000), "dl": ("ml", 100), "cl": ("ml", 10)}
MEASURED = {"g", "ml", "el", "tl", "tbsp", "tsp", "cup", "oz", "lb"}
WITHOUT_NUMBER = {"snufje", "scheutje", "handje", "pinch", "dash", "handful"}
TAKES_OF = {"cup", "clove", "can", "pack", "bag", "jar", "bunch", "slice", "sprig", "handful",
            "pinch", "dash", "tbsp", "tsp", "oz", "lb"}  # fmt: skip

_FRACTION = "[" + "".join(FRACTIONS) + "]"
_NUMBER = rf"(?:\d+\s*{_FRACTION}|{_FRACTION}|\d+\s+\d+\s*/\s*\d+|\d+\s*/\s*\d+|\d+(?:[.,]\d+)?)"
_AMOUNT = re.compile(
    rf"(?:(?P<times>\d+)\s*[x×]\s*(?=\d))?(?P<low>{_NUMBER})(?:\s*(?:-|–|à|tot|to)\s*(?P<high>{_NUMBER}))?"
)
_ABOUT = re.compile(r"^(?:ca\.?|circa|ongeveer|about|approx\.?)\s+", re.IGNORECASE)
_WORD = re.compile(r"\s*([^\W\d_]+)\.?(?=\s|$)")


def _number(text: str) -> float:
    text = text.strip()
    if text[-1] in FRACTIONS:
        return float(text[:-1].strip() or 0) + FRACTIONS[text[-1]]
    if "/" in text:
        head, _, below = text.partition("/")
        *whole, above = head.split()
        return (float(whole[0]) if whole else 0) + (float(above) / float(below) if float(below) else 0)
    return float(text.replace(",", "."))


def parse(line: str) -> dict[str, Any]:
    """Turn '2 tenen knoflook, geperst' into an amount, a unit, a name and a note."""
    line = " ".join(line.replace("\xa0", " ").split()).lstrip("-•*▢ ")
    rest = _ABOUT.sub("", line)
    quantity: float | None = None
    unit = ""
    if match := _AMOUNT.match(rest):
        amount = match["high"] or match["low"]
        after = rest[match.end() :]
        word = _WORD.match(after)
        known = UNITS.get(word[1].lower()) if word else None
        # A letter stuck to the number that is no unit: '7up', not 7 of 'up'.
        if known is not None or not after or not after[0].isalpha():
            quantity = _number(amount)
            if known in ("g", "ml") and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", amount):
                quantity *= 1000  # Dutch: 1.500 g is one and a half kilo
            quantity *= int(match["times"] or 1)
            if known is not None and word:
                unit = known
                after = after[word.end() :]
            rest = after
    elif (word := _WORD.match(rest)) and UNITS.get(word[1].lower()) in WITHOUT_NUMBER:
        quantity, unit, rest = 1, UNITS[word[1].lower()], rest[word.end() :]
    rest = rest.strip()
    if unit in TAKES_OF:
        rest = re.sub(r"^of\s+", "", rest, flags=re.IGNORECASE)
    notes = re.findall(r"\(([^)]*)\)", rest)
    name = " ".join(re.sub(r"\([^)]*\)", " ", rest).split())
    name, _, tail = name.partition(",")
    if tail.strip():
        notes.append(tail.strip())
    name = name.strip()
    if not name:  # nothing left to buy: keep the line as it was written
        return {"name": line, "quantity": None, "unit": "", "note": ""}
    return {"name": name, "quantity": quantity, "unit": unit, "note": ", ".join(n.strip() for n in notes if n.strip())}


def clean(item: str | dict[str, Any]) -> dict[str, Any]:
    """Accept a line of text, or the parts already taken apart."""
    if isinstance(item, str):
        return parse(item)
    unit = str(item.get("unit") or "").strip().lower().rstrip(".")
    quantity = item.get("quantity")
    return {
        "name": " ".join(str(item["name"]).split()),
        "quantity": float(quantity) if quantity else None,
        "unit": UNITS.get(unit, unit),
        "note": str(item.get("note") or "").strip(),
    }


def key(name: str) -> str:
    """Names that are equal here are the same product."""
    return " ".join(name.casefold().split())


def in_pantry(name: str, pantry: Iterable[str]) -> bool:
    """True for something always at home, also for 'peper en zout'."""
    have = {key(item) for item in pantry}
    parts = re.split(r"\s+(?:en|and|&)\s+", key(name))
    return key(name) in have or all(part in have for part in parts)


def add_amount(amounts: dict[str, float], quantity: float | None, unit: str) -> None:
    """Add to the amounts per unit, with grams and millilitres as the base."""
    if quantity is None:
        return
    unit, factor = TO_BASE.get(unit, (unit, 1))
    amounts[unit] = amounts.get(unit, 0) + quantity * factor


def amount_text(amounts: dict[str, float]) -> str:
    """Write amounts the way you would on a shopping list. Things you count are rounded up."""
    parts = []
    for unit, value in amounts.items():
        if unit in ("g", "ml"):
            value = max(1, round(value))
            if value >= 1000:
                value, unit = value / 1000, {"g": "kg", "ml": "l"}[unit]
        elif unit not in MEASURED:
            value = math.ceil(round(value, 3))
        parts.append(f"{f'{value:.2f}'.rstrip('0').rstrip('.')} {unit}".strip())
    return " + ".join(parts)


def item_text(name: str, amounts: dict[str, float]) -> str:
    """Write one line of the shopping list: 'Gehakt (500 g)'."""
    name = name[:1].upper() + name[1:]
    return f"{name} ({amount_text(amounts)})" if amounts else name


def read_item(text: str) -> tuple[str, dict[str, float]] | None:
    """Read back a line that item_text wrote. None when somebody typed something else."""
    match = re.fullmatch(r"(.+?) \(([^()]+)\)", text.strip())
    if not match:
        return text.strip(), {}
    amounts: dict[str, float] = {}
    for part in match[2].split(" + "):
        found = re.fullmatch(r"(\d+(?:\.\d+)?)(?: ([^\W\d]+))?", part)
        if not found or (found[2] and found[2] not in _UNITS):
            return None
        add_amount(amounts, float(found[1]), found[2] or "")
    return match[1], amounts
