# установка зависимостей проходит в 2 стадии
FROM python:3.11-slim AS builder

WORKDIR /app

# При сборке контейнера, будут установлены необходимые пакеты
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

    # Установка необходимых библиотек pip из requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

#  сборка окончательного образа
FROM python:3.11-slim

# рабочая директория
WORKDIR /app

# окружение
ENV PYTHONUNBUFFERED=1 \
    PATH=/root/.local/bin:$PATH

# копирование установленных зависимостий из сборщика 
COPY --from=builder /root/.local /root/.local

# копируем код приложения
COPY . .

EXPOSE 8000

# точка входа (конец работы сборки контейнера)
ENTRYPOINT ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "app:create_app()"]