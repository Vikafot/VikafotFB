from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from domain.book import Book
from domain.services import IssueBookService, ReturnBookService
from domain.value_objects import ISBN
from infrastructure.in_memory import InMemoryBookRepository, InMemoryLoanRepository


def main():
    books = InMemoryBookRepository()
    loans = InMemoryLoanRepository()

    book = Book(
        id=uuid4(),
        isbn=ISBN("9783161484100"),
        title="Чистый код",
        total_copies=3,
        available_copies=3,
    )
    books.save(book)

    issue = IssueBookService(books, loans)
    return_service = ReturnBookService(books, loans)

    today = date(2026, 10, 4)
    loan = issue.issue(book.id, uuid4(), today, today + timedelta(days=14))
    print("Выдано:", loan.id, "| Доступно экземпляров:", book.available_copies)

    # Возврат с просрочкой
    late = today + timedelta(days=20)
    return_service.return_book(loan.id, late, Decimal("10"))
    print("Штраф:", loan.fine.money.amount, "за", loan.fine.days_overdue, "дней")
    print("Доступно экземпляров после возврата:", book.available_copies)


if __name__ == "__main__":
    main()