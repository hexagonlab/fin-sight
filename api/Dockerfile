FROM python:3.12

WORKDIR /app

# Install poetry
RUN pip install poetry

# Install OpenJDK headless
RUN apt-get update && apt-get install -y openjdk-17-jdk-headless


# Set JAVA_HOME environment variable
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV PATH=$JAVA_HOME/bin:$PATH

# Copy project
COPY . /app/


# Project initialization:
RUN poetry config virtualenvs.create false \
  && poetry install --no-interaction --no-ansi

# Set Python path
ENV PYTHONPATH=/app

EXPOSE 3200

CMD ["poetry", "run", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "3200"]