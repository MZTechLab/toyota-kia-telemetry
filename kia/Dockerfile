FROM python:3.13-slim
WORKDIR /app
ADD --checksum=sha256:a652b63798af4d56111edda667b0c9acdf12c3da5668bcc911bb9658646f9c17 https://codeload.github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api/tar.gz/8425312e9acc630cc0b4c35d75bf66de7bd4e887 /tmp/connector.tar.gz
RUN pip install --no-cache-dir /tmp/connector.tar.gz Flask==3.1.2 waitress==3.0.2 && mkdir /data && chown 10001:10001 /data
COPY setup.py kia/app.py kia/index.html ./
USER 10001
CMD ["python","-Bu","app.py"]
COPY static ./static
