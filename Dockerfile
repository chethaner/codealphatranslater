FROM python:3.12-slim

WORKDIR /app
COPY app.py index.html languages.json ./

USER 65532:65532
EXPOSE 3001
CMD ["python", "-B", "app.py", "--host", "0.0.0.0"]
