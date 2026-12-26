import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

CITIES = [
    "Mumbai",
    "Delhi",
    "Pune",
    "Bangalore",
    "Chennai",
    "Kolkata",
    "Hyderabad",
    "Ahmedabad",
    "Jaipur",
    "Surat",
]

CATEGORIES = ["groceries", "restaurants", "travel", "fuel", "shopping"]


def make_customers(rng: random.Random, count: int, day: date) -> list[dict]:
    customers = []
    for i in range(1, count + 1):
        customer = {
            "customer_id": f"C{i:04d}",
            "name": f"Customer {i}",
            "city": rng.choice(CITIES),
            "source_updated_at": f"{day.isoformat()}T00:00:00Z",
        }
        customers.append(customer)
    return customers


def make_merchants(rng: random.Random, count: int, day: date) -> list[dict]:
    merchants = []
    for i in range(1, count + 1):
        merchant = {
            "merchant_id": f"M{i:04d}",
            "name": f"Merchant {i}",
            "city": rng.choice(CITIES),
            "category": rng.choice(CATEGORIES),
            "source_updated_at": f"{day.isoformat()}T00:00:00Z",
        }
        merchants.append(merchant)
    return merchants


def make_cards(rng: random.Random, customers: list[dict], day: date) -> list[dict]:
    cards = []
    for customer in customers:
        for _ in range(rng.randint(1, 2)):
            card = {
                "card_id": f"K{len(cards) + 1:04d}",
                "customer_id": customer["customer_id"],
                "card_type": rng.choice(["debit", "credit"]),
                "source_updated_at": f"{day.isoformat()}T00:00:00Z",
            }
            cards.append(card)
    return cards


def make_transactions(
    rng: random.Random, count: int, cards: list[dict], merchants: list[dict], day: date
) -> list[dict]:
    midnight = datetime(day.year, day.month, day.day)
    transactions = []
    for i in range(1, count + 1):
        # Stop 5 minutes before midnight, so the update below stays on the same day
        event_time = midnight + timedelta(seconds=rng.randint(0, 86399 - 300))
        updated_at = event_time + timedelta(seconds=rng.randint(1, 300))
        transaction = {
            "transaction_id": f"T{i:06d}",
            "card_id": rng.choice(cards)["card_id"],
            "merchant_id": rng.choice(merchants)["merchant_id"],
            "amount": rng.randint(100, 50000) / 100,
            "currency": "INR",
            "event_time": f"{event_time.isoformat()}Z",
            "source_updated_at": f"{updated_at.isoformat()}Z",
        }
        transactions.append(transaction)
    return transactions


def write_file(
    rng: random.Random, rows: list[dict], entity: str, day: date, root: Path
) -> Path:
    folder = root / "raw" / entity / f"ingest_date={day.isoformat()}"
    folder.mkdir(parents=True, exist_ok=True)
    file_id = f"{rng.randint(0, 0xFFFFFFFF):08x}"
    path = folder / f"{day:%Y%m%d}T235959_{file_id}.json"
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    return path


def generate(seed: int, day: date, root: Path) -> list[Path]:
    rng = random.Random(seed)
    customers = make_customers(rng, 100, day)
    merchants = make_merchants(rng, 20, day)
    cards = make_cards(rng, customers, day)
    transactions = make_transactions(rng, 1000, cards, merchants, day)
    return [
        write_file(rng, customers, "customers", day, root),
        write_file(rng, merchants, "merchants", day, root),
        write_file(rng, cards, "cards", day, root),
        write_file(rng, transactions, "transactions", day, root),
    ]


if __name__ == "__main__":
    for path in generate(seed=42, day=date(2026, 12, 25), root=Path("data")):
        print(path)
