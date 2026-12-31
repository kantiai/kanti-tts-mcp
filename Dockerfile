FROM python:3.13-slim
RUN pip install --no-cache-dir kanti-tts-mcp==1.0.1
ENTRYPOINT ["kanti-tts-mcp"]
