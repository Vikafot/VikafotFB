from datetime import date
from decimal import Decimal
from uuid import uuid4

from domain.book import Book
from domain.exceptions import DomainInvariantViolation, InvalidValueObject
from domain.reader import Reader
from domain.services import CheckoutService, ReturnBookService
from domain.value_objects import BookId, ISBN, ReaderId
from infrastructure.in_memory import (
    InMemoryBookRepository,
    InMemoryLoanRepository,
    InMemoryReaderRepository,
)

def main():
    # инфраструктура 
    books = InMemoryBookRepository()
    readers = InMemoryReaderRepository()
    loans = InMemoryLoanRepository()

    checkout_service = CheckoutService(books, readers, loans)
    return_service = ReturnBookService(books, loans)

    # подготовка данных 
    book = Book(
        book_id=BookId(uuid4()),
        title="Мастер и Маргарита",
        author="Михаил Булгаков",
        isbn=ISBN("978-5-04-116671-1"),
    )
    copy_1 = book.add_copy()
    copy_2 = book.add_copy()
    books.save(book)

    reader = Reader(
        reader_id=ReaderId(uuid4()),
        full_name="Иванов Иван",
        contacts="ivanov@example.com",
    )
    readers.save(reader)

    print("Свободных экземпляров:", book.available_count())

    # выдача 
    loan = checkout_service.checkout(
        book_id=book.id,
        copy_id=copy_1,
        reader_id=reader.id,
        issue_date=date(2026, 9, 1),
        due_date=date(2026, 9, 15),
    )
    print("Свободных экземпляров после выдачи:", book.available_count())

    # попытка выдать тот же экземпляр повторно 
    try:
        checkout_service.checkout(
            book_id=book.id,
            copy_id=copy_1,
            reader_id=reader.id,
            issue_date=date(2026, 9, 2),
            due_date=date(2026, 9, 16),
        )
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # возврат с просрочкой 
    return_service.return_book(loan.id, return_date=date(2026, 9, 20))
    print("Штраф:", loan.fine.amount, "₽")
    print("Свободных экземпляров после возврата:", book.available_count())

    # попытка закрыть ту же выдачу дважды 
    try:
        return_service.return_book(loan.id, return_date=date(2026, 9, 21))
    except DomainInvariantViolation as e:
        print("Доменное исключение:", e)

    # ошибка в объекте-значении
    try:
        ISBN("abc")
    except InvalidValueObject as e:
        print("Некорректный VO:", e)

if __name__ == "__main__":
    main()
