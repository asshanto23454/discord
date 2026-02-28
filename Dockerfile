# Use official Python image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose the port (Render uses the PORT env var, but we expose 8080 by default)
EXPOSE 8080

# Run the server
CMD ["python", "server.py"]
