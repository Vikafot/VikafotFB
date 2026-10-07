from datetime import date
from decimal import Decimal
from uuid import uuid4

from .exceptions import DomainInvariantViolation
from .loan import Loan
from .repositories import BookRepository, LoanRepository, ReaderRepository
from .value_objects import (
    BookId,
    CopyId,
    LoanId,
    LoanPeriod,
    ReaderId,
)

class CheckoutService:
    """
    Доменный сервис: операция «выдать книгу читателю».
    Затрагивает агрегаты Book и Loan одновременно.
    """

    def __init__(
        self,
        books: BookRepository,
        readers: ReaderRepository,
        loans: LoanRepository,
    ):
        self._books = books
        self._readers = readers
        self._loans = loans

    def checkout(
        self,
        book_id: BookId,
        copy_id: CopyId,
        reader_id: ReaderId,
        issue_date: date,
        due_date: date,
    ) -> Loan:
        book = self._books.get(book_id)
        reader = self._readers.get(reader_id)

        period = LoanPeriod(issue_date=issue_date, due_date=due_date)

        # 1. Изменить состояние Book
        book.checkout(copy_id)

        # 2. Создать Loan
        loan = Loan(
            loan_id=LoanId(uuid4()),
            book_id=book.id,
            copy_id=copy_id,
            reader_id=reader.id,
            period=period,
        )

        # 3. Сохранить оба агрегата
        self._books.save(book)
        self._loans.save(loan)

        return loan

class ReturnBookService:
    """
    Доменный сервис: операция «вернуть книгу».
    Затрагивает Loan (закрытие) и Book (освобождение экземпляра).
    """

    def __init__(
        self,
        books: BookRepository,
        loans: LoanRepository,
        fine_tariff: Decimal = Decimal("10"),
    ):
        self._books = books
        self._loans = loans
        self._fine_tariff = fine_tariff

    def return_book(self, loan_id: LoanId, return_date: date) -> Loan:
        loan = self._loans.get(loan_id)
        if loan.is_closed:
            raise DomainInvariantViolation("Эта выдача уже закрыта")

        # 1. Закрыть Loan (внутри — проверки и начисление штрафа)
        loan.close(return_date, self._fine_tariff)

        # 2. Освободить экземпляр в Book
        book = self._books.get(loan.book_id)
        book.return_copy(loan.copy_id)

        # 3. Сохранить оба агрегата
        self._loans.save(loan)
        self._books.save(book)

        return loan
