import logging
from rq import Queue, Worker

from app import create_app
from app.extensions import rq_redis


def main():
    logging.basicConfig(level=logging.INFO)
    app = create_app()
    with app.app_context():
        queues = [Queue(name, connection=rq_redis) for name in app.config["RQ_QUEUES"]]
        worker = Worker(queues, connection=rq_redis)
        worker.work(with_scheduler=True)


if __name__ == "__main__":
    main()
