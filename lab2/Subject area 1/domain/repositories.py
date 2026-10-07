from typing import Protocol
from uuid import UUID

from .book import Book
from .loan import Loan


class BookRepository(Protocol):
    def get(self, book_id: UUID) -> Book | None: ...
    def save(self, book: Book) -> None: ...


class LoanRepository(Protocol):
    def get(self, loan_id: UUID) -> Loan | None: ...
    def save(self, loan: Loan) -> None: ...