from friday.eval.answers import must_not_hit


def test_must_not_ignores_history_sentences():
    text = "The fee is Rs 75 per article. Under the older 2022 schedule, the fee was Rs 45 per article."
    assert not must_not_hit("Rs 45", text)
    assert must_not_hit("Rs 45", "The fee is Rs 45 per article.")
