from evaluations.runner import regression, retrieval_metrics


def test_ranking_metrics():
    metrics = retrieval_metrics(["a", "c"], ["b", "a", "c"])
    assert metrics["recall_at_5"] == 1
    assert metrics["precision_at_5"] == 2 / 3
    assert metrics["mrr"] == .5
    assert 0 < metrics["ndcg_at_5"] < 1


def test_regression_sample_guard():
    assert regression({"recall_at_5": .5}, {"recall_at_5": .9}, 20) == []
    assert regression({"recall_at_5": .5}, {"recall_at_5": .9}, 100) == ["recall_at_5"]
