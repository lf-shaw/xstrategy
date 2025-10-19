#!/bin/bash

# 启动 python language server
python /backer/lsp.py &

# 启动 backer gRPC 服务
python /backer/main.py &

# 等待所有后台进程结束
wait