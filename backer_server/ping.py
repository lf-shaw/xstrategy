import grpc

from app.protos import bs_pb2, bs_pb2_grpc


def ping():
    channel = grpc.insecure_channel("localhost:50051")
    stub = bs_pb2_grpc.BackerServiceStub(channel)
    request = bs_pb2.Ping()
    stub.ping(request)


if __name__ == "__main__":
    ping()
