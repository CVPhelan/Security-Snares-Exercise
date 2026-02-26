FROM python:3.11-slim

WORKDIR /app/app

COPY requirements.txt .

# --no-cache-dir prevents cache/image bloat
RUN pip install --no-cache-dir -r requirements.txt  

COPY app ./app

# uvicorn is your fastapi server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

EXPOSE 8000
