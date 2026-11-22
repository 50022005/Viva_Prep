import math
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence


def retrieval_metrics(ranked_ids: Sequence[str], relevant_ids: Sequence[str], k: int = 5) -> Dict[str, float]:
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("At least one relevant evidence ID is required")
    ranked = list(ranked_ids[:k])
    hits = [1 if unit_id in relevant else 0 for unit_id in ranked]
    recall = sum(hits) / len(relevant)
    reciprocal_rank = next((1.0 / index for index, hit in enumerate(hits, start=1) if hit), 0.0)
    dcg = sum(hit / math.log2(index + 1) for index, hit in enumerate(hits, start=1))
    ideal_hits = min(len(relevant), k)
    ideal_dcg = sum(1.0 / math.log2(index + 1) for index in range(1, ideal_hits + 1))
    return {
        f"recall@{k}": recall,
        "mrr": reciprocal_rank,
        f"ndcg@{k}": dcg / ideal_dcg if ideal_dcg else 0.0,
    }


def aggregate_dicts(rows: Sequence[Dict[str, float]]) -> Dict[str, float]:
    if not rows:
        return {}
    keys = rows[0]
    return {key: sum(row[key] for row in rows) / len(rows) for key in keys}


def _ranks(values: Sequence[float]) -> List[float]:
    ordered = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][1] == ordered[index][1]:
            end += 1
        mean_rank = (index + 1 + end) / 2.0
        for original_index, _ in ordered[index:end]:
            ranks[original_index] = mean_rank
        index = end
    return ranks


def spearman(left: Sequence[float], right: Sequence[float]) -> Optional[float]:
    if len(left) != len(right) or len(left) < 2:
        return None
    x = _ranks(left)
    y = _ranks(right)
    mean_x = sum(x) / len(x)
    mean_y = sum(y) / len(y)
    cov = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y, strict=True))
    var_x = sum((a - mean_x) ** 2 for a in x)
    var_y = sum((b - mean_y) ** 2 for b in y)
    if not var_x or not var_y:
        return 1.0 if x == y else 0.0
    return cov / math.sqrt(var_x * var_y)


def weighted_kappa(left: Sequence[Any], right: Sequence[Any], labels: Sequence[Any]) -> Optional[float]:
    if len(left) != len(right) or not left:
        return None
    positions = {label: index for index, label in enumerate(labels)}
    if any(value not in positions for value in [*left, *right]):
        raise ValueError("Rating contains a value not listed in labels")
    n = len(left)
    size = len(labels)
    confusion = [[0 for _ in labels] for _ in labels]
    left_counts: Counter = Counter()
    right_counts: Counter = Counter()
    for a, b in zip(left, right, strict=True):
        confusion[positions[a]][positions[b]] += 1
        left_counts[a] += 1
        right_counts[b] += 1

    denominator = max(1, size - 1) ** 2
    observed = 0.0
    expected = 0.0
    for i, label_i in enumerate(labels):
        for j, label_j in enumerate(labels):
            weight = ((i - j) ** 2) / denominator
            observed += confusion[i][j] * weight / n
            expected += left_counts[label_i] * right_counts[label_j] * weight / (n * n)
    if expected == 0:
        return 1.0 if observed == 0 else None
    return 1.0 - observed / expected


def classification_metrics(truth: Sequence[str], predicted: Sequence[str]) -> Dict[str, Any]:
    if len(truth) != len(predicted) or not truth:
        return {"accuracy": None, "macro_f1": None, "confusion_matrix": {}}
    labels = sorted(set(truth) | set(predicted))
    confusion: Dict[str, Dict[str, int]] = {label: {pred: 0 for pred in labels} for label in labels}
    for actual, guess in zip(truth, predicted, strict=True):
        confusion[actual][guess] += 1
    scores = []
    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        denom = 2 * tp + fp + fn
        scores.append((2 * tp / denom) if denom else 0.0)
    return {
        "accuracy": sum(a == b for a, b in zip(truth, predicted, strict=True)) / len(truth),
        "macro_f1": sum(scores) / len(scores),
        "confusion_matrix": confusion,
        "labels": labels,
    }


def percentile(values: Sequence[float], percent: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * percent / 100.0
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)
