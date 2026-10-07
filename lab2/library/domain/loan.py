from datetime import date
from decimal import Decimal

from .exceptions import DomainInvariantViolation
from .value_objects import (
    BookId,
    CopyId,
    Fine,
    LoanId,
    LoanPeriod,
    ReaderId,
)

class Loan:
    """
    Агрегат Loan. Корень агрегата.
    Ссылается на Book, Copy и Reader только по идентификаторам.
    Инкапсулирует инварианты: нельзя закрыть дважды; дата возврата ≥ даты выдачи;
    при просрочке штраф рассчитывается и фиксируется.
    """

    def __init__(
        self,
        loan_id: LoanId,
        book_id: BookId,
        copy_id: CopyId,
        reader_id: ReaderId,
        period: LoanPeriod,
    ):
        self._id = loan_id
        self._book_id = book_id
        self._copy_id = copy_id
        self._reader_id = reader_id
        self._period = period
        self._return_date: date | None = None
        self._fine: Fine = Fine.zero()

    # только чтение

    @property
    def id(self) -> LoanId:
        return self._id

    @property
    def book_id(self) -> BookId:
        return self._book_id

    @property
    def copy_id(self) -> CopyId:
        return self._copy_id

    @property
    def reader_id(self) -> ReaderId:
        return self._reader_id

    @property
    def period(self) -> LoanPeriod:
        return self._period

    @property
    def return_date(self) -> date | None:
        return self._return_date

    @property
    def fine(self) -> Fine:
        return self._fine

    @property
    def is_closed(self) -> bool:
        return self._return_date is not None

    # изменение состояния только через методы корня 

    def close(self, return_date: date, fine_tariff: Decimal) -> None:
        """
        Инвариант: одну и ту же выдачу нельзя закрыть дважды.
        Инвариант: дата возврата не может быть раньше даты выдачи.
        Инвариант: при просрочке штраф рассчитывается и фиксируется.
        """
        if self.is_closed:
            raise DomainInvariantViolation("Выдача уже закрыта возвратом")

        if return_date < self._period.issue_date:
            raise DomainInvariantViolation(
                "Дата возврата не может быть раньше даты выдачи"
            )

        self._return_date = return_date

        if self._period.is_overdue(return_date):
            days_overdue = (return_date - self._period.due_date).days
            self._fine = Fine(amount=fine_tariff * days_overdue)
