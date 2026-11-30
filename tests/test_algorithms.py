"""
Automata Theory Algorithms Test Suite (Phase 3)
================================================
Comprehensive tests for formal automata operations in algorithms.py:
- DFA Completion (Sink state addition)
- Unreachable state elimination
- Hopcroft's DFA Minimization
- Product BFS Language Equivalence & Counterexample generation
- Complement, Union, and Intersection
- Property-based testing comparing original vs minimized on all strings up to length 8
- Integration tests for /api/minimize, /api/complete, and /api/equivalent
"""

import itertools
import random
import pytest
from algorithms import (
    are_equivalent,
    complete,
    complement,
    intersection,
    minimize,
    remove_unreachable,
    union,
)
from app import create_app
from config import TestConfig
from dfa import DFA
from presets import PRESETS


@pytest.fixture
def client():
    test_app = create_app(TestConfig)
    with test_app.test_client() as c:
        yield c


# -----------------------------------------------------------------------------
# 1. Completion & Unreachable Removal Tests
# -----------------------------------------------------------------------------
def test_complete_incomplete_dfa():
    """Verify complete() adds a sink state and makes transition function total."""
    partial_dfa = DFA(
        states=["q0", "q1"],
        alphabet=["0", "1"],
        start_state="q0",
        accepting_states=["q1"],
        transitions={"q0": {"0": "q1"}},  # missing (q0, 1) and all q1 transitions
    )
    assert not partial_dfa.is_complete()

    comp = complete(partial_dfa)
    assert comp.is_complete()
    assert "q_sink" in comp.states
    assert comp.transitions["q0"]["1"] == "q_sink"
    assert comp.transitions["q1"]["0"] == "q_sink"
    assert comp.transitions["q1"]["1"] == "q_sink"
    assert comp.transitions["q_sink"]["0"] == "q_sink"
    assert comp.transitions["q_sink"]["1"] == "q_sink"

    # Acceptance of language should remain identical
    assert comp.accepts("0")[0] is True
    assert comp.accepts("1")[0] is False
    assert comp.accepts("00")[0] is False


def test_remove_unreachable():
    """Verify remove_unreachable eliminates orphaned states without altering language."""
    dfa = DFA(
        states=["q0", "q1", "q_orphan1", "q_orphan2"],
        alphabet=["0", "1"],
        start_state="q0",
        accepting_states=["q1", "q_orphan2"],
        transitions={
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q0", "1": "q1"},
            "q_orphan1": {"0": "q1", "1": "q_orphan2"},
            "q_orphan2": {"0": "q0", "1": "q_orphan1"},
        },
    )
    pruned = remove_unreachable(dfa)
    assert pruned.states == {"q0", "q1"}
    assert pruned.accepting_states == {"q1"}
    assert "q_orphan1" not in pruned.states
    assert "q_orphan2" not in pruned.states


# -----------------------------------------------------------------------------
# 2. DFA Minimization Tests (Hopcroft's Algorithm)
# -----------------------------------------------------------------------------
def test_minimize_redundant_states():
    """Verify that redundant equivalent states are merged."""
    # A DFA accepting strings ending with '1' built with redundant duplicate states
    # q0 and q2 are equivalent (both non-accepting, on 0 -> q0, on 1 -> q1)
    dfa = DFA(
        states=["q0", "q1", "q2"],
        alphabet=["0", "1"],
        start_state="q0",
        accepting_states=["q1"],
        transitions={
            "q0": {"0": "q2", "1": "q1"},
            "q1": {"0": "q0", "1": "q1"},
            "q2": {"0": "q0", "1": "q1"},
        },
    )
    assert len(dfa.states) == 3

    min_dfa = minimize(dfa)
    # The minimal DFA for ending with '1' has exactly 2 states
    assert len(min_dfa.states) == 2
    assert min_dfa.is_complete()

    # Test equivalence across several strings
    for test_s in ["", "0", "1", "00", "01", "10", "11", "001", "110", "111"]:
        assert min_dfa.accepts(test_s)[0] == dfa.accepts(test_s)[0]


def test_minimize_already_minimal():
    """Minimizing an already minimal DFA preserves state count."""
    dfa = DFA.from_dict(PRESETS["ends_with_01"])
    min_dfa = minimize(dfa)
    assert len(min_dfa.states) == len(dfa.states)


# -----------------------------------------------------------------------------
# 3. Equivalence & Counterexample Tests
# -----------------------------------------------------------------------------
def test_are_equivalent_identical_and_minimized():
    """Verify equivalent DFAs report True with no counterexample."""
    d1 = DFA.from_dict(PRESETS["ends_with_01"])
    d2 = minimize(d1)

    equiv, witness = are_equivalent(d1, d2)
    assert equiv is True
    assert witness is None


def test_are_equivalent_different_dfas():
    """Verify non-equivalent DFAs return False and a valid witness string."""
    d1 = DFA.from_dict(PRESETS["ends_with_01"])
    d2 = DFA.from_dict(PRESETS["contains_101"])

    equiv, witness = are_equivalent(d1, d2)
    assert equiv is False
    assert witness is not None

    # Verify witness produces conflicting verdicts
    assert d1.accepts(witness)[0] != d2.accepts(witness)[0]


# -----------------------------------------------------------------------------
# 4. Product Construction: Complement, Union, Intersection
# -----------------------------------------------------------------------------
def test_complement():
    """Verify complement accepts exactly the opposite language."""
    dfa = DFA.from_dict(PRESETS["even_zeros"])
    comp = complement(dfa)

    for s in ["", "0", "00", "000", "1", "10", "010", "1110"]:
        assert comp.accepts(s)[0] != dfa.accepts(s)[0]


def test_union_and_intersection():
    """Verify union and intersection boolean logic."""
    d_ends_1 = DFA.from_dict(PRESETS["ends_with_1"])
    d_even_0 = DFA.from_dict(PRESETS["even_zeros"])

    d_union = union(d_ends_1, d_even_0)
    d_inter = intersection(d_ends_1, d_even_0)

    test_strings = ["", "0", "1", "00", "01", "10", "11", "010", "101", "001"]
    for s in test_strings:
        acc1 = d_ends_1.accepts(s)[0]
        acc2 = d_even_0.accepts(s)[0]

        assert d_union.accepts(s)[0] == (acc1 or acc2)
        assert d_inter.accepts(s)[0] == (acc1 and acc2)


# -----------------------------------------------------------------------------
# 5. Property-Style Tests on Random Small DFAs
# -----------------------------------------------------------------------------
def test_property_minimization_preserves_language_all_strings_up_to_length_8():
    """Property test: For random small DFAs, minimize(d) accepts the exact same strings

    for all strings up to length 8, and minimized state count <= original state count.
    """
    random.seed(42)

    # Generate 5 random small DFAs
    for trial in range(5):
        num_states = random.randint(3, 6)
        states = [f"s{i}" for i in range(num_states)]
        alphabet = ["0", "1"]
        start_state = "s0"
        num_acc = random.randint(1, num_states - 1)
        accepting_states = random.sample(states, num_acc)

        transitions = {}
        for s in states:
            transitions[s] = {
                "0": random.choice(states),
                "1": random.choice(states),
            }

        dfa = DFA(
            states=states,
            alphabet=alphabet,
            start_state=start_state,
            accepting_states=accepting_states,
            transitions=transitions,
            validate=True,
        )

        min_dfa = minimize(dfa)

        # 1. Minimized state count must be <= original state count
        assert len(min_dfa.states) <= len(dfa.states)

        # 2. Compare on all binary strings up to length 8
        for length in range(9):
            for bits in itertools.product("01", repeat=length):
                test_str = "".join(bits)
                orig_acc, _, _ = dfa.accepts(test_str)
                min_acc, _, _ = min_dfa.accepts(test_str)
                assert min_acc == orig_acc, (
                    f"Mismatch on string '{test_str}' for trial {trial}: "
                    f"Original={orig_acc}, Minimized={min_acc}"
                )


# -----------------------------------------------------------------------------
# 6. API Endpoints Integration Tests
# -----------------------------------------------------------------------------
def test_api_minimize_endpoint(client):
    """Test POST /api/minimize."""
    dfa_data = PRESETS["ends_with_01"]
    res = client.post("/api/minimize", json={"dfa": dfa_data})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "dfa" in data
    assert "edge_list" in data
    assert data["minimized_states"] <= data["original_states"]


def test_api_complete_endpoint(client):
    """Test POST /api/complete."""
    partial_data = {
        "states": ["q0", "q1"],
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "accepting_states": ["q1"],
        "transitions": {"q0": {"0": "q1"}},
    }
    res = client.post("/api/complete", json={"dfa": partial_data})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "q_sink" in data["dfa"]["states"]


def test_api_equivalent_endpoint(client):
    """Test POST /api/equivalent."""
    d1 = PRESETS["ends_with_01"]
    d2 = PRESETS["even_zeros"]

    # Test distinct
    res = client.post("/api/equivalent", json={"dfa1": d1, "dfa2": d2})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["equivalent"] is False
    assert data["counterexample"] is not None

    # Test identical
    res_same = client.post("/api/equivalent", json={"dfa1": d1, "dfa2": d1})
    assert res_same.status_code == 200
    data_same = res_same.get_json()
    assert data_same["equivalent"] is True
    assert data_same["counterexample"] is None
