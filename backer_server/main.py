import datetime
import multiprocessing
import os
import time

import grpc
from concurrent import futures

# os.environ["DATASOURCE_SERVER_ADDRESS"] = "tcp://localhost:61051"

from app import app
from app.protos import bs_pb2_grpc

_ONE_DAY = datetime.timedelta(days=1)
_NUM_WORKERS = os.environ["NUM_WORKERS"] if "NUM_WORKERS" in os.environ else 4
_PORT = "50051"


def _wait_forever(server: grpc.Server):
    try:
        while True:
            time.sleep(_ONE_DAY.total_seconds())
    except KeyboardInterrupt:
        server.stop(None)


def _run_server():
    """Start a server in a subprocess."""
    options = (("grpc.so_reuseport", 1),)

    server = grpc.server(
        futures.ThreadPoolExecutor(
            max_workers=_NUM_WORKERS,
        ),
        options=options,
    )
    bs_pb2_grpc.add_BackerServiceServicer_to_server(app.BackerService(), server)
    server.add_insecure_port(f"[::]:{_PORT}")
    server.start()
    _wait_forever(server)


def serve():
    workers = []
    for _ in range(_NUM_WORKERS):
        # NOTE: It is imperative that the worker subprocesses be forked before
        # any gRPC servers start up. See
        # https://github.com/grpc/grpc/issues/16001 for more details.
        worker = multiprocessing.Process(target=_run_server)
        worker.start()
        workers.append(worker)

    for worker in workers:
        worker.join()


if __name__ == "__main__":
    serve()
