from app.services.groq_service import _GROQ_MAX_PROMPT_CHARS, truncate_for_groq


def test_truncate_for_groq_unchanged_when_short():
    text = "hello"
    assert truncate_for_groq(text) == text


def test_truncate_for_groq_truncates_long_text():
    text = "x" * (_GROQ_MAX_PROMPT_CHARS + 100)
    out = truncate_for_groq(text)
    assert len(out) <= _GROQ_MAX_PROMPT_CHARS
    assert "truncated for Groq TPM" in out
