FROM python:3.12-slim
WORKDIR /code
COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY app ./app
CMD ["uvicorn", "app.search:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
