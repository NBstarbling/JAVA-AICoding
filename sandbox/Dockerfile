FROM python:3.12-slim
RUN useradd -m sandbox
USER sandbox
WORKDIR /tmp
COPY run.py /run.py
ENTRYPOINT ["python", "/run.py"]
