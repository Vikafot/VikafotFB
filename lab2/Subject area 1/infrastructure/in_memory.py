from uuid import UUID

from domain.book import Book
from domain.loan import Loan


class InMemoryBookRepository:
    def __init__(self):
        self._data: dict[UUID, Book] = {}

    def get(self, book_id: UUID) -> Book | None:
        return self._data.get(book_id)

    def save(self, book: Book) -> None:
        self._data[book.id] = book


class InMemoryLoanRepository:
    def __init__(self):
        self._data: dict[UUID, Loan] = {}

    def get(self, loan_id: UUID) -> Loan | None:
        return self._data.get(loan_id)

    def save(self, loan: Loan) -> None:
        self._data[loan.id] = loan