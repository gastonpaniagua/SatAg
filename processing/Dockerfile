FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml ./
COPY src src
RUN pip install --no-cache-dir --no-deps .
RUN useradd --create-home satag
USER satag
CMD ["python", "-u", "-m", "satag.worker"]
