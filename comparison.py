"""One selling unit per product. Never infer equivalent package sizes."""
import re


def compare(products, query, unit, quantity, ceiling):
    terms = query.casefold().split()
    matches = []
    for p in products:
        name = f"{p['name']} {p['aliases'] or ''}".casefold()
        if unit and p["unit"] != unit:
            continue
        if not all(term in name for term in terms):
            continue
        cost = round(p["unit_price"] * quantity, 2)
        if p["current_stock"] >= quantity and 0 <= cost <= ceiling:
            matches.append((cost, p))
    return sorted(matches, key=lambda pair: (pair[0], pair[1]["name"]))


def shopping_reply(message, products):
    match = re.fullmatch(r"compare\s+(.+?)(?:\s+under\s+(\d+(?:\.\d{1,2})?))?\s*",
                         message.strip(), re.I)
    if not match:
        return None
    term, cap = match.groups()
    rows = compare(products, term, None, 1, float(cap or "inf"))
    if not rows:
        return "No in-stock matches for one unit. Try a shorter name or higher budget."
    return "In stock · price per listed unit (check pack sizes)\n\n" + "\n\n".join(
        f"{p['name']} · Rs. {cost:,.2f} / {p['unit']}" for cost, p in rows[:6])
