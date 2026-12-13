from lit_graph.search.engine import AcademicSearchEngine
from lit_graph.search.s2_client import SemanticScholarClient


def test_academic_search_pre_ranking():
    engine = AcademicSearchEngine()
    paper_a = {
        "title": "Mechanistic Interpretability Circuits",
        "abstract": "We analyze circuits in large language models.",
        "year": 2024,
        "citation_count": 300,
        "influential_citation_count": 40
    }
    paper_b = {
        "title": "General AI Overview",
        "abstract": "Short overview text.",
        "year": 2017,
        "citation_count": 1,
        "influential_citation_count": 0
    }

    score_a = engine._calculate_pre_rank_heuristic(paper_a, "Mechanistic Interpretability")
    score_b = engine._calculate_pre_rank_heuristic(paper_b, "Mechanistic Interpretability")

    assert score_a > score_b


def test_s2_search_handles_null_metadata(monkeypatch):
    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {
                "data": [
                    {
                        "paperId": "abc",
                        "title": "A paper",
                        "authors": None,
                        "year": 2020,
                        "venue": None,
                        "abstract": None,
                        "url": "https://example.org/abc",
                        "citationCount": 1,
                        "influentialCitationCount": 0,
                        "openAccessPdf": None,
                        "externalIds": None,
                    },
                    {
                        "title": "Missing id",
                        "authors": [],
                    },
                ]
            }
    monkeypatch.setattr(
        "lit_graph.search.s2_client.request_with_retry",
        lambda *args, **kwargs: Response(),
    )
    results = SemanticScholarClient().search("query")
    assert len(results) == 1
    assert results[0]["authors"] == []
    assert results[0]["abstract"] == ""
