FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pytoyoda==7.0.4 Flask==3.1.2 waitress==3.0.2 && mkdir /data && chown 10001:10001 /data
COPY setup.py toyota/app.py toyota/index.html ./
USER 10001
CMD ["python","-Bu","app.py"]
COPY static ./static
