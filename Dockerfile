FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Railway define PORT dinámicamente; usamos forma shell para expandir la variable
CMD uvicorn agent.main:app --host 0.0.0.0 --port ${PORT:-8000}
