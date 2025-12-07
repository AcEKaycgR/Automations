FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt && \
    playwright install --with-deps
ENV OUTPUT_BASE=/output-run
CMD ["bash"]
