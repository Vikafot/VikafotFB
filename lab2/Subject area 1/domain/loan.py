from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from .exceptions import DomainInvariantViolation
from .value_objects import Fine, LoanPeriod


@dataclass
class Loan:
    id: UUID
    book_id: UUID           # связь с Book — ТОЛЬКО по id
    reader_id: UUID         # связь с Reader — ТОЛЬКО по id
    period: LoanPeriod
    return_date: date | None = None
    fine: Fine | None = None

    def is_open(self) -> bool:
        return self.return_date is None

    def close(self, return_date: date, rate_per_day: Decimal) -> Fine:
        if not self.is_open():
            raise DomainInvariantViolation("Выдача уже закрыта возвратом")
        if return_date < self.period.issue_date:
            raise DomainInvariantViolation("Дата возврата раньше даты выдачи")

        self.return_date = return_date

        if self.period.is_overdue(return_date):
            self.fine = Fine.calculate(self.period, return_date, rate_per_day)
        else:
            from .value_objects import Money
            self.fine = Fine(money=Money(amount=Decimal("0")), days_overdue=0)
        return self.fine

        return self.fine