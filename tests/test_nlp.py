"""NLP utility tests."""

from src import nlp


def test_normalize_strips_noise():
    text = "Visit https://example.com or mail me@x.com!! PLEASE fix"
    cleaned = nlp.normalize(text)
    assert "http" not in cleaned
    assert "me@x.com" not in cleaned
    assert "@" not in cleaned


def test_tokenize_removes_stopwords():
    tokens = nlp.tokenize("There is a very large pothole on the road")
    assert "pothole" in tokens
    assert "the" not in tokens
    assert "is" not in tokens


def test_sentiment_negative():
    label, score = nlp.analyze_sentiment("This is terrible and dangerous, a child was injured")
    assert label == "Negative"
    assert score < 0


def test_sentiment_positive():
    label, score = nlp.analyze_sentiment("Thank you, the issue was resolved very quickly, great work")
    assert label == "Positive"
    assert score > 0


def test_sentiment_negation_flips():
    _, plain = nlp.analyze_sentiment("the service is good")
    _, negated = nlp.analyze_sentiment("the service is not good")
    assert negated < plain


def test_keywords_extracted():
    keywords = nlp.extract_keywords("overflowing garbage bin near the market, garbage everywhere")
    assert "garbage" in keywords
