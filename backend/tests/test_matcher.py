from app.services.matcher import find_matches


def test_finds_iam_workaround_first(repo):
    q = "403 Forbidden storage.objects.get denied for runtime service account artifact bucket rollout"
    m = find_matches(repo, q, ["403 Forbidden storage.objects.get"])
    assert m and "storage.objects.get" in m[0].title
    assert m[0].status == "Verified Workaround" and m[0].workaround


def test_unrelated_query_scores_low(repo):
    assert find_matches(repo, "zzz qqq unrelated", [], min_score=0.5) == []
