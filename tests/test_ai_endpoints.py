"""
AI Endpoints Test Suite (Phase 5)
==================================
Unit tests for Groq AI endpoints (/api/ai-create and /api/ai-verify) using mocked requests.post:
- Success path for AI DFA creation with minimality reporting
- Self-correction verification loop triggering and resolution
- Error handling for missing API key, bad JSON output, and failed LLM responses
- AI verification audit endpoint with academic insights and static rule fallback
"""

import json
from unittest.mock import MagicMock, patch
import pytest
from app import create_app
from config import TestConfig
from presets import PRESETS


@pytest.fixture
def client():
    test_app = create_app(TestConfig)
    with test_app.test_client() as c:
        yield c


# -----------------------------------------------------------------------------
# 1. /api/ai-create Tests
# -----------------------------------------------------------------------------
def test_ai_create_missing_key(client):
    """When GROQ_API_KEY is not configured, /api/ai-create returns 500."""
    with patch.dict("os.environ", {"GROQ_API_KEY": ""}):
        app_no_key = create_app(TestConfig)
        app_no_key.config["GROQ_API_KEY"] = ""
        with app_no_key.test_client() as c:
            res = c.post("/api/ai-create", json={"description": "Ends with 01"})
            assert res.status_code == 500
            data = res.get_json()
            assert data["success"] is False
            assert "Groq API key not configured" in data["error"]


def test_ai_create_empty_description(client):
    """Empty or whitespace description returns 400."""
    res = client.post("/api/ai-create", json={"description": "   "})
    assert res.status_code == 400
    data = res.get_json()
    assert data["success"] is False


@patch("requests.post")
def test_ai_create_success(mock_post, client):
    """Successful AI generation returns valid DFA, verification results, and minimality."""
    client.application.config["GROQ_API_KEY"] = "mock_key"

    mock_llm_response = {
        "states": ["q0", "q1", "q2"],
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "accepting_states": ["q2"],
        "transitions": {
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q1", "1": "q2"},
            "q2": {"0": "q1", "1": "q0"},
        },
        "explanation": "Accepts strings ending with '01'.",
        "test_cases": [
            {"input": "01", "expected": True, "reason": "ends with 01"},
            {"input": "1001", "expected": True, "reason": "ends with 01"},
            {"input": "10", "expected": False, "reason": "does not end with 01"},
            {"input": "0", "expected": False, "reason": "does not end with 01"},
        ],
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": json.dumps(mock_llm_response)}}]
    }
    mock_post.return_value = mock_resp

    res = client.post("/api/ai-create", json={"description": "Binary strings ending with 01"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["dfa"]["start_state"] == "q0"
    assert "minimality" in data
    assert data["minimality"]["is_minimal"] is True
    assert data["verification_loop"]["verified"] is True
    assert data["verification_loop"]["tests_passed"] == 4


@patch("requests.post")
def test_ai_create_bad_json(mock_post, client):
    """Malformed non-JSON output from LLM returns 502."""
    client.application.config["GROQ_API_KEY"] = "mock_key"

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": "Sorry, I cannot generate this automaton."}}]
    }
    mock_post.return_value = mock_resp

    res = client.post("/api/ai-create", json={"description": "Invalid description"})
    assert res.status_code == 502
    data = res.get_json()
    assert data["success"] is False
    assert "AI Generation failed" in data["error"]


@patch("requests.post")
def test_ai_create_self_correction_loop(mock_post, client):
    """When the first candidate fails a pre-flight test case, self-correction triggers."""
    client.application.config["GROQ_API_KEY"] = "mock_key"

    # Candidate 1: Flawed DFA where '01' is mistakenly rejected
    flawed_dfa = {
        "states": ["q0", "q1"],
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "accepting_states": ["q0"],  # wrong accepting state
        "transitions": {
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q0", "1": "q1"},
        },
        "explanation": "Flawed machine.",
        "test_cases": [
            {"input": "01", "expected": True, "reason": "must accept 01"},
        ],
    }

    # Candidate 2: Corrected DFA
    corrected_dfa = {
        "states": ["q0", "q1", "q2"],
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "accepting_states": ["q2"],
        "transitions": {
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q1", "1": "q2"},
            "q2": {"0": "q1", "1": "q0"},
        },
        "explanation": "Corrected machine.",
        "test_cases": [
            {"input": "01", "expected": True, "reason": "must accept 01"},
        ],
    }

    resp1 = MagicMock()
    resp1.status_code = 200
    resp1.json.return_value = {"choices": [{"message": {"content": json.dumps(flawed_dfa)}}]}

    resp2 = MagicMock()
    resp2.status_code = 200
    resp2.json.return_value = {"choices": [{"message": {"content": json.dumps(corrected_dfa)}}]}

    mock_post.side_effect = [resp1, resp2]

    res = client.post("/api/ai-create", json={"description": "Needs self-correction test"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["verification_loop"]["iterations"] == 2
    assert data["verification_loop"]["verified"] is True


# -----------------------------------------------------------------------------
# 2. /api/ai-verify Tests
# -----------------------------------------------------------------------------
@patch("requests.post")
def test_ai_verify_with_mocked_llm(mock_post, client):
    """Test AI audit with mocked LLM response."""
    client.application.config["GROQ_API_KEY"] = "mock_key"

    llm_audit = {
        "recognized_language": "L = {w ∈ {0, 1}* | w ends in '01'}",
        "pedagogical_explanation": "Tracks suffix state.",
        "correctness_score": 98,
        "viva_questions": ["What is the language?", "Why are 3 states needed?"],
        "audit_tests": [
            {"input": "01", "expected": True, "note": "minimal positive"},
            {"input": "10", "expected": False, "note": "negative check"},
        ],
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"choices": [{"message": {"content": json.dumps(llm_audit)}}]}
    mock_post.return_value = mock_resp

    dfa_data = PRESETS["ends_with_01"]
    res = client.post("/api/ai-verify", json={"dfa": dfa_data})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["structural_summary"]["is_total"] is True
    assert data["audit"]["correctness_score"] == 98
    assert len(data["audit"]["viva_questions"]) == 2
    assert len(data["audit"]["verified_tests"]) == 2


def test_ai_verify_static_fallback_without_key(client):
    """When no API key is present, /api/ai-verify returns static rule audit."""
    client.application.config["GROQ_API_KEY"] = ""
    dfa_data = PRESETS["ends_with_01"]

    res = client.post("/api/ai-verify", json={"dfa": dfa_data})
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["structural_summary"]["is_total"] is True
    assert "audit" in data
    assert data["audit"]["correctness_score"] >= 90
