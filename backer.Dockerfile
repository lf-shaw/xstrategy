FROM jupyter/minimal-notebook:python-3.11

RUN pip install --no-cache-dir --upgrade --timeout=100 \
    pandas \
    numpy \
    backer \
    'fastapi[all]' \
    grpcio \
    grpcio-tools \
    grpcio-status \
    protobuf \
    'pyright[nodejs]' \
    -i https://slf:zdsf734d@shaolw.myqnapcloud.com:6009

# 设置 npm 镜像
RUN npm config set registry https://registry.npmmirror.com/

RUN pip install --upgrade backer \
    -i https://slf:zdsf734d@shaolw.myqnapcloud.com:6009

# 复制文件夹的内容到 /backer
COPY ./backer_server /backer

USER root

# 确保脚本有执行权限
RUN chmod +x /backer/start.sh

USER ${NB_UID}

WORKDIR /backer

# 启动
CMD ["/backer/start.sh"]