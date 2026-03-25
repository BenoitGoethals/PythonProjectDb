import csv
import random
import string
from datetime import date, timedelta
from pathlib import Path

rng = random.Random(42)
OUT = Path("csv")
OUT.mkdir(exist_ok=True)


def rand_str(k=6):
    return "".join(rng.choices(string.ascii_lowercase, k=k)).capitalize()


def rand_date():
    return (date(2020, 1, 1) + timedelta(days=rng.randint(0, 1800))).isoformat()


def rand_bool():
    return rng.choice(["true", "false"])


SCHEMAS = [
    ("customers", [
        ("customer_id", "int"), ("first_name", "str"), ("last_name", "str"),
        ("email", "str"), ("age", "int"), ("balance", "float"),
        ("active", "bool"), ("created_at", "date"),
    ]),
    ("products", [
        ("product_id", "int"), ("name", "str"), ("category", "str"),
        ("price", "float"), ("stock", "int"), ("available", "bool"), ("added_date", "date"),
    ]),
    ("orders", [
        ("order_id", "int"), ("customer_id", "int"), ("product_id", "int"),
        ("quantity", "int"), ("total", "float"), ("shipped", "bool"), ("order_date", "date"),
    ]),
    ("employees", [
        ("emp_id", "int"), ("name", "str"), ("department", "str"),
        ("salary", "float"), ("years", "int"), ("full_time", "bool"), ("hire_date", "date"),
    ]),
    ("sales", [
        ("sale_id", "int"), ("region", "str"), ("rep", "str"),
        ("amount", "float"), ("units", "int"), ("returned", "bool"), ("sale_date", "date"),
    ]),
    ("inventory", [
        ("item_id", "int"), ("item_name", "str"), ("warehouse", "str"),
        ("qty_on_hand", "int"), ("unit_cost", "float"), ("reorder", "bool"), ("last_updated", "date"),
    ]),
    ("transactions", [
        ("txn_id", "int"), ("account", "str"), ("type", "str"),
        ("amount", "float"), ("fee", "float"), ("flagged", "bool"), ("txn_date", "date"),
    ]),
    ("users", [
        ("user_id", "int"), ("username", "str"), ("country", "str"),
        ("logins", "int"), ("score", "float"), ("verified", "bool"), ("joined", "date"),
    ]),
    ("shipments", [
        ("shipment_id", "int"), ("origin", "str"), ("destination", "str"),
        ("weight", "float"), ("items", "int"), ("express", "bool"), ("shipped_on", "date"),
    ]),
    ("reviews", [
        ("review_id", "int"), ("product", "str"), ("reviewer", "str"),
        ("rating", "int"), ("helpfulness", "float"), ("verified_purchase", "bool"), ("reviewed_on", "date"),
    ]),
    ("tickets", [
        ("ticket_id", "int"), ("subject", "str"), ("priority", "str"),
        ("response_hours", "float"), ("attempts", "int"), ("resolved", "bool"), ("opened_on", "date"),
    ]),
    ("projects", [
        ("project_id", "int"), ("title", "str"), ("owner", "str"),
        ("budget", "float"), ("team_size", "int"), ("active", "bool"), ("start_date", "date"),
    ]),
    ("subscriptions", [
        ("sub_id", "int"), ("plan", "str"), ("user", "str"),
        ("monthly_fee", "float"), ("months", "int"), ("auto_renew", "bool"), ("start_date", "date"),
    ]),
    ("loans", [
        ("loan_id", "int"), ("borrower", "str"), ("lender", "str"),
        ("principal", "float"), ("term_months", "int"), ("defaulted", "bool"), ("issued_on", "date"),
    ]),
    ("flights", [
        ("flight_id", "int"), ("airline", "str"), ("route", "str"),
        ("price", "float"), ("seats", "int"), ("on_time", "bool"), ("departure", "date"),
    ]),
    ("vehicles", [
        ("vehicle_id", "int"), ("make", "str"), ("model", "str"),
        ("price", "float"), ("mileage", "int"), ("electric", "bool"), ("listed_on", "date"),
    ]),
    ("courses", [
        ("course_id", "int"), ("title", "str"), ("instructor", "str"),
        ("fee", "float"), ("enrolled", "int"), ("certified", "bool"), ("start_date", "date"),
    ]),
    ("properties", [
        ("property_id", "int"), ("address", "str"), ("city", "str"),
        ("price", "float"), ("bedrooms", "int"), ("for_sale", "bool"), ("listed_on", "date"),
    ]),
    ("events", [
        ("event_id", "int"), ("name", "str"), ("venue", "str"),
        ("ticket_price", "float"), ("capacity", "int"), ("sold_out", "bool"), ("event_date", "date"),
    ]),
    ("sensors", [
        ("sensor_id", "int"), ("location", "str"), ("type", "str"),
        ("reading", "float"), ("alerts", "int"), ("active", "bool"), ("recorded_at", "date"),
    ]),
]


def make_value(t: str) -> str:
    if t == "int":
        return str(rng.randint(1, 10000))
    if t == "float":
        return str(round(rng.uniform(1.0, 99999.0), 2))
    if t == "bool":
        return rand_bool()
    if t == "date":
        return rand_date()
    return rand_str(rng.randint(4, 8))


for name, cols in SCHEMAS:
    path = OUT / f"{name}.csv"
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([c[0] for c in cols])
        for _ in range(10000):
            writer.writerow([make_value(t) for _, t in cols])
    print(f"  created {path.name}  ({len(cols)} cols, 10 000 rows)")

print(f"\nDone — {len(SCHEMAS)} CSV files in ./{OUT}/")
