"""
Scalability and Graph Analysis Test Suite (Phase 2)
===================================================
Tests Phase 2 deliverables:
- Configurable limits enforcement (MAX_STATES, MAX_ALPHABET, MAX_INPUT_LENGTH)
- Fast DFA.accepts() equivalence with DFA.simulate()
- Graph methods: reachable_states(), dead_states(), missing_transitions(), is_complete()
- Trace truncation (max_trace_steps) and trace suppression (include_trace=False)
- /health endpoint, TTL caching, and JSON error handling
"""

import pytest
from app import app, create_app
from config import Config, TestConfig
from dfa import DFA
from presets import PRESETS


@pytest.fixture
def client():
    test_app = create_app(TestConfig)
    with test_app.test_client() as c:
        yield c


# -----------------------------------------------------------------------------
# 1. Configurable Limits Enforcement
# -----------------------------------------------------------------------------
def test_limit_max_states_enforced(client):
    """Ensure DFA with more states than MAX_STATES returns 400."""
    too_many_states = [f"q{i}" for i in range(Config.MAX_STATES + 5)]
    payload = {
        "states": too_many_states,
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "accepting_states": ["q0"],
        "transitions": {},
    }
    # Test on /api/validate
    res_val = client.post("/api/validate", json=payload)
    assert res_val.status_code == 400
    assert "exceeds limit" in res_val.get_json()["error"]

    # Test on /api/simulate
    res_sim = client.post("/api/simulate", json={"dfa": payload, "input_string": "0"})
    assert res_sim.status_code == 400
    assert "exceeds limit" in res_sim.get_json()["error"]

    # Test on /api/ai-verify
    res_ver = client.post("/api/ai-verify", json={"dfa": payload})
    assert res_ver.status_code == 400
    assert "exceeds limit" in res_ver.get_json()["error"]


def test_limit_max_alphabet_enforced(client):
    """Ensure DFA with more alphabet symbols than MAX_ALPHABET returns 400."""
    too_many_symbols = [f"s_{i}" for i in range(Config.MAX_ALPHABET + 5)]
    payload = {
        "states": ["q0"],
        "alphabet": too_many_symbols,
        "start_state": "q0",
        "accepting_states": ["q0"],
        "transitions": {},
    }
    res_val = client.post("/api/validate", json=payload)
    assert res_val.status_code == 400
    assert "Alphabet size" in res_val.get_json()["error"]


def test_limit_max_input_length_enforced(client):
    """Ensure input_string exceeding MAX_INPUT_LENGTH returns 400."""
    dfa_data = PRESETS["ends_with_01"]
    long_input = "0" * (Config.MAX_INPUT_LENGTH + 10)
    res = client.post("/api/simulate", json={"dfa": dfa_data, "input_string": long_input})
    assert res.status_code == 400
    assert "Input string length" in res.get_json()["error"]


# -----------------------------------------------------------------------------
# 2. Fast Engine: DFA.accepts() vs DFA.simulate()
# -----------------------------------------------------------------------------
def test_dfa_accepts_fast_path():
    """Verify DFA.accepts() returns identical verdicts and final states as simulate()."""
    dfa = DFA.from_dict(PRESETS["ends_with_01"])

    test_cases = ["01", "101", "1001", "00", "10", "111", ""]
    for s in test_cases:
        sim_res = dfa.simulate(s)
        acc, f_state, status = dfa.accepts(s)
        assert acc == sim_res.accepted
        assert f_state == sim_res.final_state
        assert status == sim_res.status

    # Test invalid symbol
    acc, f_state, status = dfa.accepts("012")
    assert acc is False
    assert f_state is None
    assert status == "REJECTED_INVALID_SYMBOL"

    # Test missing transition (using partial DFA)
    partial_dfa = DFA(
        states=["q0", "q1"],
        alphabet=["0", "1"],
        start_state="q0",
        accepting_states=["q1"],
        transitions={"q0": {"0": "q1"}},  # no transition for '1'
    )
    acc, f_state, status = partial_dfa.accepts("1")
    assert acc is False
    assert f_state == "q0"
    assert status == "REJECTED_MISSING_TRANSITION"


# -----------------------------------------------------------------------------
# 3. Graph Analysis Methods
# -----------------------------------------------------------------------------
def test_dfa_graph_analysis_methods():
    """Test reachable_states, dead_states, missing_transitions, and is_complete."""
    dfa = DFA(
        states=["q0", "q1", "q_unreachable", "q_dead"],
        alphabet=["0", "1"],
        start_state="q0",
        accepting_states=["q1"],
        transitions={
            "q0": {"0": "q1", "1": "q_dead"},
            "q1": {"0": "q1", "1": "q0"},
            "q_dead": {"0": "q_dead", "1": "q_dead"},
            "q_unreachable": {"0": "q1", "1": "q0"},
        },
    )

    # 1. Reachable states
    reachable = dfa.reachable_states()
    assert reachable == {"q0", "q1", "q_dead"}
    assert "q_unreachable" not in reachable

    # 2. Dead states (states that cannot reach any accepting state)
    dead = dfa.dead_states()
    assert dead == {"q_dead"}

    # 3. Completeness
    assert dfa.is_complete() is True
    assert len(dfa.missing_transitions()) == 0

    # Test incomplete DFA
    partial = DFA(
        states=["p0", "p1"],
        alphabet=["0", "1"],
        start_state="p0",
        accepting_states=["p1"],
        transitions={"p0": {"0": "p1"}},
    )
    assert partial.is_complete() is False
    missing = partial.missing_transitions()
    assert ("p0", "1") in missing
    assert ("p1", "0") in missing
    assert ("p1", "1") in missing


# -----------------------------------------------------------------------------
# 4. Simulation Trace Truncation & Suppression
# -----------------------------------------------------------------------------
def test_api_simulate_include_trace_false(client):
    """Test include_trace=False returns result without trace records."""
    dfa_data = PRESETS["ends_with_01"]
    res = client.post(
        "/api/simulate",
        json={"dfa": dfa_data, "input_string": "1001", "include_trace": False},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["result"]["accepted"] is True
    assert data["result"]["trace"] == []
    assert data["result"]["trace_truncated"] is False


def test_api_simulate_max_trace_steps_truncation(client):
    """Test max_trace_steps truncates long traces and sets trace_truncated=True."""
    dfa_data = PRESETS["ends_with_01"]
    res = client.post(
        "/api/simulate",
        json={"dfa": dfa_data, "input_string": "100101", "max_trace_steps": 3},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert len(data["result"]["trace"]) == 3
    assert data["result"]["trace_truncated"] is True
    assert data["result"]["accepted"] is True


# -----------------------------------------------------------------------------
# 5. Health Endpoint & Consistent Error Handlers
# -----------------------------------------------------------------------------
def test_health_endpoint(client):
    """Verify /health returns 200 and healthy status."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"
    assert data["service"] == "dfa-simulator"


def test_404_error_handler(client):
    """Verify unknown route returns consistent JSON 404."""
    res = client.get("/api/non_existent_endpoint")
    assert res.status_code == 404
    data = res.get_json()
    assert data["success"] is False
    assert "Endpoint not found" in data["error"]


def test_ttl_cache_expiry():
    """Verify in-memory TTLCache stores, retrieves, and expires entries."""
    import time
    from cache import TTLCache

    cache = TTLCache(default_ttl=1)
    cache.set("key1", {"result": "ok"})
    assert cache.get("key1") == {"result": "ok"}
    assert len(cache) == 1

    time.sleep(1.05)
    assert cache.get("key1") is None
    assert len(cache) == 0


def test_large_input_million_chars_fast_path():
    """Verify that a 1,000,000 character string processes rapidly with accepts() / include_trace=False."""
    import time

    dfa = DFA.from_dict(PRESETS["ends_with_01"])
    # 1,000,000 characters ending in 01
    large_input = ("10" * 500_000)[:-2] + "01"

    start_time = time.perf_counter()
    accepted, final_state, status = dfa.accepts(large_input)
    elapsed = time.perf_counter() - start_time

    assert accepted is True
    assert final_state == "q2"
    assert status == "ACCEPTED"
    # Execution of 1,000,000 transitions in Python should complete in under 0.5s
    assert elapsed < 0.5, f"Simulation took too long: {elapsed:.4f}s"

