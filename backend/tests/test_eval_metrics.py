import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "eval" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from metrics import classification_metrics, retrieval_metrics, spearman, weighted_kappa  # noqa: E402


def test_retrieval_metrics_use_ranked_relevant_ids():
    result = retrieval_metrics(["unit-a", "unit-b", "unit-c"], ["unit-b", "unit-c"], k=3)

    assert result["recall@3"] == 1.0
    assert result["mrr"] == 0.5
    assert 0 < result["ndcg@3"] < 1


def test_weighted_kappa_and_spearman_handle_perfect_and_reverse_ratings():
    assert weighted_kappa([1, 2, 3], [1, 2, 3], [1, 2, 3]) == 1.0
    assert spearman([1, 2, 3], [3, 2, 1]) == -1.0


def test_classification_metrics_include_confusion_matrix():
    result = classification_metrics(["correct", "wrong"], ["correct", "correct"])

    assert result["accuracy"] == 0.5
    assert result["confusion_matrix"]["wrong"]["correct"] == 1
