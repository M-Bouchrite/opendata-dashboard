FROM python:3.13-slim
WORKDIR /app
COPY server.py parking.py availability.py bolzano.json .
USER 65534:65534
EXPOSE 8000
CMD ["python", "-u", "server.py"]
