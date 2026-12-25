FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY pyproject.toml ./
COPY src src
RUN pip install --no-cache-dir --no-deps .
# Mismo número de usuario que el backend: comparten la carpeta de mapas.
RUN useradd --uid 10001 --create-home satag && install -d -o satag /mapas
USER satag
CMD ["python", "-u", "-m", "satag.worker"]
