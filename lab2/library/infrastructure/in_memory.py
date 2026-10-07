from uuid import UUID

from domain.book import Book
from domain.exceptions import EntityNotFound
from domain.loan import Loan
from domain.reader import Reader
from domain.value_objects import BookId, LoanId, ReaderId

class InMemoryBookRepository:
    def __init__(self):
        self._storage: dict[UUID, Book] = {}

    def get(self, book_id: BookId) -> Book:
        try:
            return self._storage[book_id.value]
        except KeyError:
            raise EntityNotFound(f"Book {book_id.value} не найден")

    def save(self, book: Book) -> None:
        self._storage[book.id.value] = book

class InMemoryReaderRepository:
    def __init__(self):
        self._storage: dict[UUID, Reader] = {}

    def get(self, reader_id: ReaderId) -> Reader:
        try:
            return self._storage[reader_id.value]
        except KeyError:
            raise EntityNotFound(f"Reader {reader_id.value} не найден")

    def save(self, reader: Reader) -> None:
        self._storage[reader.id.value] = reader

class InMemoryLoanRepository:
    def __init__(self):
        self._storage: dict[UUID, Loan] = {}

    def get(self, loan_id: LoanId) -> Loan:
        try:
            return self._storage[loan_id.value]
        except KeyError:
            raise EntityNotFound(f"Loan {loan_id.value} не найден")

    def save(self, loan: Loan) -> None:
        self._storage[loan.id.value] = loan

    def find_active(self, book_id: BookId, reader_id: ReaderId) -> Loan | None:
        for loan in self._storage.values():
            if (
                not loan.is_closed
                and loan.book_id == book_id
                and loan.reader_id == reader_id
            ):
                return loan
        return None
