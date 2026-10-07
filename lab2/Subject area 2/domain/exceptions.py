class DomainError(Exception):
    """Базовое доменное исключение."""


class DomainInvariantViolation(DomainError):
    """Нарушено бизнес-правило предметной области."""


class InvalidValueObject(DomainError):
    """Некорректное значение value object."""