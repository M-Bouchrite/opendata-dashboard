FROM python:3.13-slim
WORKDIR /app
COPY dashboard_server.py datasets.py index.html dashboard.css dashboard.js main.js tests.html ./
ENV BIND_HOST=0.0.0.0
USER 65534:65534
EXPOSE 8080
CMD ["python", "-B", "-u", "dashboard_server.py"]
