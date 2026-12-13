from lit_graph.agent.validator import LiteratureValidator


def test_validator_stages(mock_llm, sample_paper):
    validator = LiteratureValidator(mock_llm)

    # Fast consolidated candidate check
    is_valid = validator.validate_candidate(
        sample_paper,
        topic="Mechanistic Interpretability",
        requirements="Published after 2021"
    )

    assert is_valid is True
    assert sample_paper.topic_relevance_score == 8.5
    assert sample_paper.requirements_met is True


def test_validator_parses_string_booleans(sample_paper):
    class StringBoolLLM:
        def generate_json(self, prompt, system_prompt=""):
            return {
                "is_relevant": "false",
                "meets_requirements": "true",
                "topic_score": "7.5",
                "reason": "model returned strings",
            }

    validator = LiteratureValidator(StringBoolLLM())
    assert validator.validate_candidate(sample_paper, "topic", "requirements") is False
    assert sample_paper.requirements_met is True
    assert sample_paper.topic_relevance_score == 7.5


def test_validator_accepts_numeric_booleans(sample_paper):
    class NumericBoolLLM:
        def generate_json(self, prompt, system_prompt=""):
            return {"is_relevant": 1, "meets_requirements": 0, "topic_score": 6}

    validator = LiteratureValidator(NumericBoolLLM())
    assert validator.validate_candidate(sample_paper, "topic", "requirements") is False
