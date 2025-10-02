# 1. Select Base Image (Python for ARM64 Architecture)
FROM python:3.11-slim

# 2. Install System Dependencies and Build Tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    libevdev2 \
    build-essential \
    linux-libc-dev \
    && rm -rf /var/lib/apt/lists/*

# 3. Set Working Directory
WORKDIR /app

# 4. Install Python Libraries
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy Script
COPY app.py .

# 6. Command to Run When Container Starts
CMD ["python3", "app.py"]
