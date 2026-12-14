FROM python:3.13-slim
WORKDIR /app
COPY datasets.py ./
COPY microservice/__init__.py microservice/server.py ./microservice/
ENV BIND_HOST=0.0.0.0
USER 65534:65534
EXPOSE 8000
CMD ["python", "-B", "-u", "-m", "microservice.server"]
