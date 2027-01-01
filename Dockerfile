FROM python:3.12-slim
WORKDIR /app
COPY api.py checks.sql fixtures.sql ./
USER 10001:10001
EXPOSE 8090
CMD ["python", "-B", "api.py", "--container"]
