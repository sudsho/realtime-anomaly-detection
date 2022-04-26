import numpy as np

from src.eval import confusion, precision_recall


def test_confusion_basic():
    yt = np.array([0, 0, 1, 1])
    yp = np.array([0, 1, 1, 0])
    c = confusion(yt, yp)
    assert c == {"tp": 1, "fp": 1, "tn": 1, "fn": 1}


def test_precision_recall_perfect():
    yt = np.array([0, 1, 1, 0])
    p, r, f1 = precision_recall(yt, yt.copy())
    assert p == 1.0
    assert r == 1.0
    assert f1 == 1.0


def test_precision_recall_all_zero():
    yt = np.array([0, 1, 1])
    yp = np.zeros_like(yt)
    p, r, f1 = precision_recall(yt, yp)
    assert p == 0.0 or p == 0
    assert r == 0.0
    assert f1 == 0.0
