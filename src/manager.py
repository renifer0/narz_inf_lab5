from typing import List

from src.models import (
    Apartment,
    ApartmentSettlement,
    Bill,
    Parameters,
    Tenant,
    TenantSettlement,
    Transfer,
)


class Manager:
    def __init__(self, parameters: Parameters):
        self.parameters = parameters

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []

        self.load_data()

    def load_data(self):
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)

    def check_tenants_apartment_keys(self) -> bool:
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment_costs(
        self,
        apartment_key: str,
        year: int | None = None,
        month: int | None = None,
    ) -> float:
        if apartment_key not in self.apartments:
            raise ValueError(f"Apartment '{apartment_key}' does not exist")

        if month is not None and not (1 <= month <= 12):
            raise ValueError(f"Invalid month: {month}. Must be between 1 and 12")

        if year is None and month is not None:
            raise ValueError("Year must be specified when month is provided")

        total = 0.0
        for bill in self.bills:
            if bill.apartment != apartment_key:
                continue
            if year is not None and bill.settlement_year != year:
                continue
            if month is not None and bill.settlement_month != month:
                continue
            total += bill.amount_pln

        return float(total)

    def create_apartment_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement:
        if apartment_key not in self.apartments:
            raise ValueError(f"Apartment '{apartment_key}' does not exist")

        if not (1 <= month <= 12):
            raise ValueError(f"Invalid month: {month}. Must be between 1 and 12")

        total_bills_pln = self.get_apartment_costs(apartment_key, year, month)
        total_rent_pln = float(
            sum(
                tenant.rent_pln
                for tenant in self.tenants.values()
                if tenant.apartment == apartment_key
            )
        )
        total_due_pln = total_rent_pln + total_bills_pln

        return ApartmentSettlement(
            apartment=apartment_key,
            month=month,
            year=year,
            total_rent_pln=total_rent_pln,
            total_bills_pln=total_bills_pln,
            total_due_pln=total_due_pln,
        )

    def create_tenant_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement]:
        apartment_tenants = [
            (tenant_key, tenant)
            for tenant_key, tenant in self.tenants.items()
            if tenant.apartment == apartment_settlement.apartment
        ]

        if not apartment_tenants:
            return []

        bills_share = apartment_settlement.total_bills_pln / len(apartment_tenants)
        settlement_id = (
            f"{apartment_settlement.apartment}-"
            f"{apartment_settlement.year}-"
            f"{apartment_settlement.month}"
        )

        settlements: List[TenantSettlement] = []
        for tenant_key, tenant in apartment_tenants:
            total_due_pln = tenant.rent_pln + bills_share
            balance_pln = -total_due_pln
            settlements.append(
                TenantSettlement(
                    tenant=tenant_key,
                    apartment_settlement=settlement_id,
                    month=apartment_settlement.month,
                    year=apartment_settlement.year,
                    rent_pln=tenant.rent_pln,
                    bills_pln=bills_share,
                    total_due_pln=total_due_pln,
                    balance_pln=balance_pln,
                )
            )

        return settlements