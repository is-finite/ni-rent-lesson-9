import pytest

from src.manager import Manager
from src.models import (
    ApartmentSettlement,
    Bill,
    Parameters,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
)


def test_settlement_due_between_tanants_and_apartment() -> None:
    manager = Manager(Parameters())

    settlement: ApartmentSettlement = manager.get_settlement("apart-polanka", 2025, 1)

    tenants_settlements: list[TenantSettlement] = manager.create_tenants_settlements(
        settlement
    )
    assert len(tenants_settlements) == 3

    total_due = sum(
        [tenant_settlement.total_due_pln for tenant_settlement in tenants_settlements]
    )
    assert total_due == settlement.total_due_pln


def test_debtors_calculation() -> None:
    manager = Manager(Parameters())

    debtors = manager.get_debtors("apart-polanka", 2025, 1)
    assert len(debtors) == 0

    debtors = manager.get_debtors("apart-polanka", 2025, 2)
    assert len(debtors) == 3


def test_tax_calculation() -> None:
    manager = Manager(Parameters())

    tax = manager.calculate_tax(2025, 1, 0.085)
    assert tax == 638  # 0.085 * 7500.0

    tax = manager.calculate_tax(2025, 2, 0.085)
    assert tax == 0


def test_deposits_calculation() -> None:
    manager = Manager(Parameters())

    deposit_balance = manager.check_deposits()
    assert deposit_balance == -8700.0  # no deposit in transfers

    manager.transfers.append(
        Transfer(
            tenant="tenant-1",
            date="2025-01-01",
            settlement_year=None,
            settlement_month=None,
            amount_pln=1000.0,
            type="deposit",
        )
    )

    deposit_balance = manager.check_deposits()
    assert deposit_balance == -7700.0  # 1000.0 deposit in transfers


def test_annual_balance_calculation() -> None:
    manager = Manager(Parameters())

    annual_balance = manager.get_annual_balance(2025)
    assert annual_balance == 6490.0  # 7500.0 in transfers minus 910.0 in bills

    manager.bills.append(
        Bill(
            apartment="apart-polanka",
            date_due="2025-02-15",
            settlement_year=2025,
            settlement_month=5,
            amount_pln=500.0,
            type="rent",
        )
    )

    manager.bills.append(
        Bill(
            apartment="apart-polanka",
            date_due="2025-02-15",
            settlement_year=2025,
            settlement_month=5,
            amount_pln=4500.0,
            type="renovation",
        )
    )

    annual_balance = manager.get_annual_balance(2025)
    assert (
        annual_balance == 1490.0
    )  # 7500.0 in transfers minus 910.0 in bills minus new bills 500.0 and 4500.0


def test_apartment_has_any_bills() -> None:
    manager = Manager(Parameters())

    has_bills = manager.has_any_bills("apart-polanka", 2025, 1)
    assert has_bills

    has_bills = manager.has_any_bills("apart-polanka", 2025, 3)
    assert not has_bills


def test_min_max_transfer_amount() -> None:
    manager = Manager(Parameters())

    success = manager.check_transfers_amount_range()
    assert success

    manager.transfers[-1].amount_pln = 10000
    success = manager.check_transfers_amount_range()
    assert not success

    manager.transfers[-1].amount_pln = -3000
    success = manager.check_transfers_amount_range()
    assert not success


def test_tenant_blacklist_check() -> None:
    manager = Manager(Parameters())

    is_blacklisted = manager.check_tenant_blacklist("Jan Pawlak")
    assert not is_blacklisted

    manager.tenants_blacklist.append(
        TenantBlacklistEntry(tenant="Jan Pawlak", reason="Previous unpaid rent")
    )

    is_blacklisted = manager.check_tenant_blacklist("Jan Pawlak")
    assert is_blacklisted


def test_transfer_valid_with_tenant_agreement() -> None:
    manager = Manager(Parameters())

    is_valid = manager.check_transfers_tenant()
    assert is_valid

    manager.transfers.append(
        Transfer(
            tenant="non-existing-tenant",
            date="2025-01-01",
            settlement_year=2025,
            settlement_month=1,
            amount_pln=1000.0,
            type="rent",
        )
    )

    is_valid = manager.check_transfers_tenant()
    assert not is_valid

    manager.transfers.pop()
    manager.transfers.append(
        Transfer(
            tenant="tenant-1",
            date="2025-01-01",
            settlement_year=1999,
            settlement_month=1,
            amount_pln=1000.0,
            type="rent",
        )
    )

    is_valid = manager.check_transfers_tenant()
    assert not is_valid


def test_apartment_events_report() -> None:
    manager = Manager(Parameters())
    assert manager.apartment_events == []

    manager.load_additional_data()
    assert len(manager.apartment_events) == 3

    report = manager.generate_apartment_events_report("apart-polanka")
    assert len(report) == 3
    assert all(event.apartment == "apart-polanka" for event in report)

    manager.apartment_events[0].solved = True
    report = manager.generate_apartment_events_report("apart-polanka")
    assert len(report) == 2
    assert all(not event.solved for event in report)

    report = manager.generate_apartment_events_report(
        "apart-polanka", only_unsolved=False
    )
    assert len(report) == 3

    with pytest.raises(ValueError, match="Apartment key does not exist"):
        manager.generate_apartment_events_report("apartment-1")


def test_invalid_month_and_apartment_key() -> None:
    manager = Manager(Parameters())
    month_error = "Month must be between 1 and 12"

    with pytest.raises(ValueError, match=month_error):
        manager.get_settlement("apart-polanka", 2025, 13)
    assert manager.get_settlement("apartment-1", 2025, 1) is None

    invalid_month_settlement = ApartmentSettlement(
        key="apart-polanka-2025-13",
        apartment="apart-polanka",
        month=13,
        year=2025,
        total_due_pln=0.0,
    )
    with pytest.raises(ValueError, match=month_error):
        manager.create_tenants_settlements(invalid_month_settlement)

    unknown_apartment_settlement = ApartmentSettlement(
        key="apartment-1-2025-1",
        apartment="apartment-1",
        month=1,
        year=2025,
        total_due_pln=0.0,
    )
    assert manager.create_tenants_settlements(unknown_apartment_settlement) is None

    with pytest.raises(ValueError, match=month_error):
        manager.get_debtors("apart-polanka", 2025, 0)

    with pytest.raises(ValueError, match=month_error):
        manager.has_any_bills("apart-polanka", 2025, 13)
    with pytest.raises(ValueError, match="Apartment key does not exist"):
        manager.has_any_bills("apartment-1", 2025, 1)
