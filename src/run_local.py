"""run a local end-to-end pipeline without docker.

useful for quick smoke tests: fits a tiny model, produces a fixed number of
events, then drains the topic by scoring them inline. requires a running kafka
on localhost:9092.
"""
import argparse
import multiprocessing as mp
import os
import pickle
import time

from src.consumer import run as run_consumer
from src.producer import run as run_producer
from src.train import train


def _train_if_needed(cfg_path: str, model_path: str) -> None:
    if os.path.exists(model_path):
        return
    train(cfg_path, n_samples=2000, out_path=model_path)


def main(cfg_path: str, model_path: str, n_events: int, rate: int) -> None:
    _train_if_needed(cfg_path, model_path)

    consumer_proc = mp.Process(target=run_consumer, args=(cfg_path, model_path), daemon=True)
    consumer_proc.start()
    time.sleep(2)

    producer_proc = mp.Process(target=run_producer, args=(cfg_path, rate, n_events))
    producer_proc.start()
    producer_proc.join()
    time.sleep(3)

    consumer_proc.terminate()
    consumer_proc.join(timeout=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/dev.yaml")
    p.add_argument("--model", default="models/ensemble.pkl")
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--rate", type=int, default=20)
    args = p.parse_args()
    main(args.config, args.model, args.n, args.rate)
