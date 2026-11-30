FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py ./
COPY backend ./backend
COPY public ./public
RUN useradd -m -u 1000 appuser && mkdir -p /app/.data && chown -R appuser:appuser /app
USER appuser
ENV PORT=3000 HOST=0.0.0.0 PYTHONUNBUFFERED=1
EXPOSE 3000
CMD ["python3", "app.py"]
