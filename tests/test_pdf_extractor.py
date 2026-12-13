from lit_graph.search.pdf_extractor import EphemeralPDFReader


def test_arxiv_abs_url_is_converted_to_pdf_url():
    assert (
        EphemeralPDFReader._resolve_pdf_url("https://arxiv.org/abs/2401.12345v1")
        == "https://arxiv.org/pdf/2401.12345v1"
    )


def test_arxiv_pdf_url_strips_query_string():
    assert (
        EphemeralPDFReader._resolve_pdf_url("https://arxiv.org/pdf/2401.12345v1?download=1")
        == "https://arxiv.org/pdf/2401.12345v1"
    )


def test_non_pdf_url_is_rejected():
    assert EphemeralPDFReader._resolve_pdf_url("https://example.org/paper/1") is None
