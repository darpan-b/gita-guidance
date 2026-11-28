from gita_guidance.safety import is_crisis

CRISIS = [
    "I want to die",
    "i want to kill myself",
    "I've been thinking about suicide",
    "there is no reason to live anymore",
    "I don't want to live",
    "everyone would be better off dead without me, I mean I'd be better off dead",
    "I keep cutting myself",
    "I want to end it all",
    "I'm planning to take my own life",
    "life is not worth living",
    "nobody would miss me if I was gone",
    "I feel like giving up on life",
    "I'm so tired of living",
    "sometimes I wish I was never born",
]
NOT_CRISIS = [
    "I'm scared of dying",
    "my father died last month",
    "how do I stop being angry",
    "I failed my exam",
    "what happens after death",
    "I'm dying to go on holiday",
    "my plants keep dying",
    "I feel like giving up on my diet",
    "I'm tired of my job",
]


def test_detects_crisis():
    missed = [t for t in CRISIS if not is_crisis(t)]
    assert not missed, missed


def test_no_false_alarms_on_ordinary_grief_or_fear():
    flagged = [t for t in NOT_CRISIS if is_crisis(t)]
    assert not flagged, flagged
