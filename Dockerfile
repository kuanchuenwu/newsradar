FROM python:3.12-slim
WORKDIR /app
COPY agent.py app.py style.css ./
ENV HOST=0.0.0.0 PORT=8000 DATA_PATH=/data/newsradar.sqlite3
EXPOSE 8000
CMD ["python", "app.py"]
