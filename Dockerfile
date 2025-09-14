# Use official lightweight Python image
FROM python:3.11-slim

# Set working directory inside container
WORKDIR /app/file_visualizer_dash

# Install system dependencies (for pandas, Excel, etc.)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (better caching)
COPY requirements.txt .

# Create virtual environment
RUN python -m venv /opt/venv

# Upgrade pip in venv and install dependencies
RUN /opt/venv/bin/pip install --upgrade pip
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Copy app source code
COPY . .

# Set venv Python as default
ENV PATH="/opt/venv/bin:$PATH"

# Expose Dash default port
EXPOSE 8050

# Run the Dash app
CMD ["python", "main.py"]
