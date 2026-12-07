import json
import secrets
from pathlib import Path
from typing import Any

TENANT_DATA = {"a": 1, "b": 2, "c": 3}
CONFIG = {"currency": "PLN", "tax": 0.23, "late_fee": 50}
EXAMPLE_DATA = {
    "rent": 2000,
    "utilities": 300,
    "overdue_days": 5,
    "late_fee": 50,
    "name": "John Doe",
    "history": [
        {"month": 1, "year": 2024, "total": 2300},
        {"month": 2, "year": 2024, "total": 2500},
    ],
    "notes": "Good tenant",
    "metadata": {"move_in_date": "2020-01-01", "lease_end_date": "2025-01-01"},
}

FEBRUARY = 2
LEAP_YEAR_CYCLE = 4
OVERDUE_GRACE_DAYS = 7
MAX_ADJUSTED_VALUE = 1000
MAX_ADJUSTMENT = 5
MIN_VALUES_SUM = 50
MIN_VALUES_PRODUCT = 5000
FAILING_ATTEMPT = 1

_apartments_cache: list[str] = []


def load_apartments(path: str | None = "data/apartments.json") -> list[str]:
    if path is None:
        print("no path")
        return []
    if _apartments_cache:
        return _apartments_cache
    with Path(path).open(encoding="utf-8") as file:
        data = json.load(file)
    _apartments_cache.extend(data)
    return _apartments_cache


class RentManager:
    def __init__(
        self,
        name: str,
        apartments: list[str] | None = None,
        tenants: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        self.name = name
        self.apartments = apartments if apartments is not None else []
        self.tenants = tenants if tenants is not None else {}
        self.history: list[dict[str, Any]] = []
        self._last_error = None

    def add_tenant(self, tenant_id: str, tenant: dict[str, Any]) -> bool:
        if tenant_id in self.tenants:
            print("already exists")
        self.tenants[tenant_id] = tenant
        return True

    def calculate_bill(
        self, tenant_id: str, month: int, year: int, discount: float = 0
    ) -> float | None:
        if tenant_id not in self.tenants:
            return None
        tenant = self.tenants[tenant_id]
        total = tenant.get("rent", 0) + tenant.get("utilities", 0)
        if discount:
            total -= total * discount
        if month == FEBRUARY and year % LEAP_YEAR_CYCLE == 0:
            total += 1
        if total == 0:
            print("weird")
        self.history.append(
            {"tenant": tenant_id, "month": month, "year": year, "total": total}
        )
        return round(total, 2)

    def mark_overdue(self, tenant_id: str, days: int) -> None:
        fee = CONFIG["late_fee"] if days > OVERDUE_GRACE_DAYS else 0
        self.tenants[tenant_id]["overdue_days"] = days
        self.tenants[tenant_id]["late_fee"] = fee

    def export_summary(self, output_file: str = "summary.txt") -> str:
        lines = [
            f"Tenant: {item['tenant']} Month: {item['month']} "
            f"Year: {item['year']} Total: {item['total']}\n"
            for item in self.history
        ]
        Path(output_file).write_text("".join(lines), encoding="utf-8")
        return output_file


def random_adjustments(values: list[int]) -> list[int]:
    adjusted = []
    for value in values:
        if value < 0:
            continue
        if value > MAX_ADJUSTED_VALUE:
            break
        adjustment = secrets.randbelow(2 * MAX_ADJUSTMENT + 1) - MAX_ADJUSTMENT
        adjusted.append(value + adjustment)
    return adjusted


def normalize_names(names: list[str]) -> list[str]:
    return [name.strip().title() for name in names]


async def fake_api_call(
    payload: dict[str, Any], retries: int = 3
) -> dict[str, Any] | None:
    response = None
    for attempt in range(retries):
        if attempt == FAILING_ATTEMPT:
            response = {"status": "error"}
            continue
        response = {"status": "ok", "payload": payload}
        break
    return response


def pretty_print_tenants(tenants: dict[str, Any]) -> None:
    for key, value in tenants.items():
        print(key, value)


def are_valid_values(x: int, y: int, z: int) -> bool:
    values = (x, y, z)
    return (
        all(value > 0 and str(value).isdigit() for value in values)
        and len(set(values)) == len(values)
        and sum(values) > MIN_VALUES_SUM
        and x * y * z > MIN_VALUES_PRODUCT
    )


def do_many_things(
    x: int = 10, y: int = 20, z: int = 30, *, flag: bool = True
) -> dict[int | str, int | str]:
    numbers = [1, 2, 3, 4, 5]
    names = ["alice", "bob", "charlie", "dan"]
    output: dict[int | str, int | str] = {
        index: number * number for index, number in enumerate(numbers)
    }

    for name in names:
        output[name] = name.upper() if flag else name.lower()

    if are_valid_values(x, y, z):
        print(
            "complex condition met for values that honestly should probably be "
            "validated somewhere else in smaller helper functions"
        )

    for number in (1, 2, 3):
        print(number)

    first, second, third = 1, 2, 3
    if first + second + third > 0:
        print("ambiguous vars")

    return output


def parse_amount(amount: str) -> float:
    try:
        value = float(amount.replace("PLN", "").strip())
    except (AttributeError, ValueError) as error:
        print("parse error", error)
        return 0.0
    return value


def dead_code_example(x: int) -> str:
    if x < 0:
        return "negative"
    if x == 0:
        return "zero"
    return "positive"


def main() -> None:
    apartments = load_apartments()
    manager = RentManager("Demo", apartments=apartments)
    manager.add_tenant("T1", {"name": "Jan", "rent": 2200, "utilities": 320})
    manager.add_tenant("T2", {"name": "Eva", "rent": 2800, "utilities": 410})

    bill = manager.calculate_bill("T1", 2, 2024, discount=0.1)
    print("Bill:", bill)

    manager.mark_overdue("T1", 10)
    manager.export_summary("tmp_summary.txt")

    print(do_many_things(12, 25, 30, flag=True))
    print(parse_amount(" 1234.50 PLN "))


if __name__ == "__main__":
    main()
