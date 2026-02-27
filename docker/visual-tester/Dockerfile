FROM python:3.12-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:99

# Install system dependencies
RUN apt-get update && apt-get install -y \
    # Xvfb for virtual display
    xvfb \
    # Fonts
    fonts-liberation \
    fonts-noto-color-emoji \
    # Browser dependencies
    libgbm-dev \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    # Utilities
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    playwright==1.40.0 \
    openai==1.6.0 \
    anthropic==0.8.0 \
    google-generativeai==0.3.0 \
    pillow==10.1.0 \
    tenacity==8.2.3

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

# Create app directory
WORKDIR /app

# Copy shinka package
COPY shinka/ /app/shinka/

# Create artifacts directory
RUN mkdir -p /app/artifacts

# Entry point script
COPY docker/visual-tester/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "-m", "shinka.visual_testing.visual_tester"]
