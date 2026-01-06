FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy proto files and generate
COPY --from=protos /protos ./protos
RUN python -m grpc_tools.protoc \
    -I./protos \
    --python_out=./generated \
    --grpc_python_out=./generated \
    ./protos/*.proto || true

# Copy application code
COPY . .

# Create media directory
RUN mkdir -p /app/media

EXPOSE 50051

CMD ["python", "-m", "service"]

