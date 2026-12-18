from app.ml.donor_sim import ASK_TIERS, donation_probability, sample_contexts


def test_simulator_probabilities_are_bounded():
    contexts = sample_contexts(200, __import__("numpy").random.default_rng(5))
    for ask in ASK_TIERS:
        p = donation_probability(contexts, ask)
        assert ((p >= 0) & (p <= 1)).all()


def test_tiers_are_sorted_ascending():
    assert ASK_TIERS == sorted(ASK_TIERS)
    assert ASK_TIERS[0] > 0
