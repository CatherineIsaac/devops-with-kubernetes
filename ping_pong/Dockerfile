FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "psycopg[binary]>=3.2.3"
COPY app.py .
CMD ["python", "app.py"]
