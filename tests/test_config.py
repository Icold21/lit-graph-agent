import pytest
from pydantic import ValidationError

from lit_graph.config import Settings


@pytest.mark.parametrize(
    "field",
    ["max_papers_per_run", "max_concepts_per_paper", "candidate_eval_limit", "llm_max_retries"],
)
def test_settings_reject_zero_for_positive_fields(field):
    with pytest.raises(ValidationError):
        Settings(**{field: 0})


def test_settings_allow_zero_citation_expansion():
    settings = Settings(citation_expansion_limit=0)
    assert settings.citation_expansion_limit == 0
