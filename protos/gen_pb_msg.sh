#!/bin/bash
/opt/anaconda3/envs/pyweb/bin/python -m grpc_tools.protoc --proto_path=. --python_out=../backer_server --grpc_python_out=../backer_server --pyi_out=../backer_server ./app/protos/bs.proto
/opt/anaconda3/envs/pyweb/bin/python -m grpc_tools.protoc --proto_path=. --python_out=../ --grpc_python_out=../ --pyi_out=../ ./app/protos/bs.proto