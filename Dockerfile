FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy project metadata and install Python dependencies.
# cpu-only torch: the default linux wheel drags in ~2GB of CUDA libs we can't use.
COPY pyproject.toml README.md ./
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu .

# Run the application
CMD ["python", "main.py"]
