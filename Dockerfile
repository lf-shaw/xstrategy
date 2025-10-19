FROM python:3.11

COPY ./requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade --timeout=100 \
    -r /code/requirements.txt \
    -i https://slf:zdsf734d@shaolw.myqnapcloud.com:6009

RUN pip install --no-cache-dir --upgrade --timeout=100 \
    pandas \
    numpy \
    backer \
    black \
    -i https://slf:zdsf734d@shaolw.myqnapcloud.com:6009

# 可以被 volumns 映射覆盖
COPY ./app /code/app

# 工作目录
WORKDIR /code

# 依据是否覆盖，调用的文件有所不同，一般调试时通过映射覆盖
CMD ["uvicorn", "app.app:app", "--host", "0.0.0.0", "--port", "8077", "--reload"]