from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

from .book import Book
from .exceptions import DomainInvariantViolation
from .loan import Loan
from .repositories import BookRepository, LoanRepository
from .value_objects import LoanPeriod


class IssueBookService:
    """Выдача книги: затрагивает Book и Loan."""

    def __init__(self, books: BookRepository, loans: LoanRepository):
        self.books = books
        self.loans = loans

    def issue(
        self,
        book_id: UUID,
        reader_id: UUID,
        issue_date: date,
        due_date: date,
    ) -> Loan:
        book = self.books.get(book_id)
        if book is None:
            raise DomainInvariantViolation("Книга не найдена")

        book.issue_copy()          # инвариант №1 внутри агрегата
        self.books.save(book)

        loan = Loan(
            id=uuid4(),
            book_id=book.id,       # только id
            reader_id=reader_id,   # только id
            period=LoanPeriod(issue_date=issue_date, due_date=due_date),
        )
        self.loans.save(loan)
        return loan


class ReturnBookService:
    """Возврат книги: затрагивает Loan и Book."""

    def __init__(self, books: BookRepository, loans: LoanRepository):
        self.books = books
        self.loans = loans

    def return_book(
        self,
        loan_id: UUID,
        return_date: date,
        rate_per_day: Decimal,
    ) -> Loan:
        loan = self.loans.get(loan_id)
        if loan is None:
            raise DomainInvariantViolation("Выдача не найдена")

        loan.close(return_date, rate_per_day)   # инварианты №3, №4, №7
        self.loans.save(loan)

        book = self.books.get(loan.book_id)
        if book is None:
            raise DomainInvariantViolation("Книга не найдена")
        book.return_copy()
        self.books.save(book)
        return loan