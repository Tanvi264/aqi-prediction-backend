# Stage 1: Builder - Installs dependencies efficiently in an isolated environment.
FROM python:3.11-slim AS builder

WORKDIR /app

# Install pipenv to manage dependencies
RUN pip install pipenv

# Copy the Pipfile and Pipfile.lock to leverage Docker layer caching
COPY Pipfile Pipfile.lock ./

# Generate requirements.txt from Pipfile.lock and install packages
RUN pipenv lock --requirements > requirements.txt
RUN pip install --no-cache-dir --prefix="/install" -r requirements.txt

# Stage 2: Runner - Creates the final, lean production image.
FROM python:3.11-slim

WORKDIR /app

# Copy the installed dependencies from the builder stage
COPY --from=builder /install /usr/local

# Copy the application source code and the machine learning model
COPY ./app /app/app
COPY ./model.pkl /app/model.pkl

# Expose the port the app will run on
EXPOSE 8000

# Define the command to run the Uvicorn server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]