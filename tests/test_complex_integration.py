import pytest

from src.manager import Manager
from src.models import Apartment, ApartmentSettlement, Bill, Parameters, TenantSettlement


def test_get_apartment_costs():
    manager = Manager(Parameters())

    # Mieszkanie ma rachunki w podanym miesiącu
    assert manager.get_apartment_costs("apart-polanka", 2025, 1) == 910.0

    # Rok się zgadza, ale brak rachunków w danym miesiącu
    assert manager.get_apartment_costs("apart-polanka", 2025, 2) == 0.0

    # Brak rachunków w innym roku
    assert manager.get_apartment_costs("apart-polanka", 2024, 1) == 0.0

    # Nieistniejące mieszkanie
    with pytest.raises(ValueError):
        manager.get_apartment_costs("non-existent-apartment", 2025, 1)


def test_get_apartment_costs_flexible_and_invalid_month():
    manager = Manager(Parameters())
    manager.bills.append(
        Bill(
            amount_pln=200.0,
            date_due="2025-05-15",
            apartment="apart-polanka",
            settlement_year=2025,
            settlement_month=4,
            type="internet",
        )
    )
    manager.bills.append(
        Bill(
            amount_pln=300.0,
            date_due="2024-07-15",
            apartment="apart-polanka",
            settlement_year=2024,
            settlement_month=6,
            type="water",
        )
    )

    # Suma dla całego roku (bez podania miesiąca)
    assert manager.get_apartment_costs("apart-polanka", 2025) == 1110.0
    assert manager.get_apartment_costs("apart-polanka", 2024) == 300.0
    assert manager.get_apartment_costs("apart-polanka", 2023) == 0.0

    # Suma z całej historii (bez podania roku i miesiąca)
    assert manager.get_apartment_costs("apart-polanka") == 1410.0

    # Nieprawidłowy miesiąc
    with pytest.raises(ValueError):
        manager.get_apartment_costs("apart-polanka", 2025, 13)

    with pytest.raises(ValueError):
        manager.get_apartment_costs("apart-polanka", 2025, 0)

    with pytest.raises(ValueError):
        manager.get_apartment_costs("apart-polanka", 2025, -2)


def test_create_apartment_settlement():
    manager = Manager(Parameters())

    # Rozliczenie dla miesiąca z rachunkami
    settlement_jan = manager.create_apartment_settlement("apart-polanka", 2025, 1)
    assert isinstance(settlement_jan, ApartmentSettlement)
    assert settlement_jan.apartment == "apart-polanka"
    assert settlement_jan.year == 2025
    assert settlement_jan.month == 1
    assert settlement_jan.total_bills_pln == 910.0
    assert settlement_jan.total_rent_pln == 4200.0
    assert settlement_jan.total_due_pln == 5110.0

    # Rozliczenie dla miesiąca bez rachunków
    settlement_feb = manager.create_apartment_settlement("apart-polanka", 2025, 2)
    assert isinstance(settlement_feb, ApartmentSettlement)
    assert settlement_feb.apartment == "apart-polanka"
    assert settlement_feb.year == 2025
    assert settlement_feb.month == 2
    assert settlement_feb.total_bills_pln == 0.0
    assert settlement_feb.total_rent_pln == 4200.0
    assert settlement_feb.total_due_pln == 4200.0

    # Nieistniejące mieszkanie i błędny miesiąc
    with pytest.raises(ValueError):
        manager.create_apartment_settlement("unknown-apart", 2025, 1)

    with pytest.raises(ValueError):
        manager.create_apartment_settlement("apart-polanka", 2025, 13)


def test_create_tenant_settlements():
    manager = Manager(Parameters())
    apartment_settlement = manager.create_apartment_settlement("apart-polanka", 2025, 1)

    # Przypadek 1: Mieszkanie ma 3 najemców (2 lub więcej)
    settlements_multi = manager.create_tenant_settlements(apartment_settlement)
    assert len(settlements_multi) == 3
    assert all(isinstance(s, TenantSettlement) for s in settlements_multi)

    by_tenant = {s.tenant: s for s in settlements_multi}
    expected_share = 910.0 / 3

    assert by_tenant["tenant-1"].rent_pln == 1500.0
    assert by_tenant["tenant-1"].bills_pln == pytest.approx(expected_share)
    assert by_tenant["tenant-1"].total_due_pln == pytest.approx(1500.0 + expected_share)
    assert by_tenant["tenant-1"].balance_pln == pytest.approx(-(1500.0 + expected_share))

    assert by_tenant["tenant-2"].rent_pln == 1400.0
    assert by_tenant["tenant-2"].bills_pln == pytest.approx(expected_share)
    assert by_tenant["tenant-2"].total_due_pln == pytest.approx(1400.0 + expected_share)
    assert by_tenant["tenant-2"].balance_pln == pytest.approx(-(1400.0 + expected_share))

    assert by_tenant["tenant-3"].rent_pln == 1300.0
    assert by_tenant["tenant-3"].bills_pln == pytest.approx(expected_share)
    assert by_tenant["tenant-3"].total_due_pln == pytest.approx(1300.0 + expected_share)
    assert by_tenant["tenant-3"].balance_pln == pytest.approx(-(1300.0 + expected_share))

    # Przypadek 2: Mieszkanie ma tylko 1 najemcę
    manager_single = Manager(Parameters())
    manager_single.tenants = {"tenant-1": manager_single.tenants["tenant-1"]}
    settlement_single_apt = manager_single.create_apartment_settlement(
        "apart-polanka", 2025, 1
    )
    settlements_single = manager_single.create_tenant_settlements(settlement_single_apt)

    assert len(settlements_single) == 1
    assert settlements_single[0].tenant == "tenant-1"
    assert settlements_single[0].rent_pln == 1500.0
    assert settlements_single[0].bills_pln == 910.0
    assert settlements_single[0].total_due_pln == 2410.0
    assert settlements_single[0].balance_pln == -2410.0

    # Przypadek 3: Mieszkanie nie ma żadnych najemców
    manager.apartments["apart-empty"] = Apartment(
        key="apart-empty",
        name="Empty Apartment",
        location="Empty Street 1",
        area_m2=40.0,
        rooms={"room-1": {"name": "Room 1", "area_m2": 25.0}},
    )
    settlement_empty_apt = manager.create_apartment_settlement("apart-empty", 2025, 1)
    settlements_empty = manager.create_tenant_settlements(settlement_empty_apt)

    assert settlements_empty == []
    assert len(settlements_empty) == 0