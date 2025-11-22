FROM pytorch/pytorch:2.0.0-cuda11.7-cudnn8

# Install system dependencies
RUN apt-get update && apt-get install -y \
    tesseract-ocr-all \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY *.py /app/
COPY models/ /app/models/

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV CUDA_VISIBLE_DEVICES=0

# Run the application
CMD ["python", "main.py", "--mode", "batch", "--input", "/data/input", "--output", "/data/output"]