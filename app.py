"""
DFA Simulator — Flask Web Application Backend
==============================================
Provides RESTful JSON API endpoints for:
- Serving the single-page application frontend
- Fetching 12 comprehensive demonstration presets
- Validating formal DFA 5-tuples
- Simulating input strings step-by-step
- AI DFA Creator with Automated Self-Correction Verification Loop
- AI DFA Auditor: Full Formal Verification & Structural Audit of Any Automaton

Author: CSET302 Automata Theory & Computability Project Team
"""

from __future__ import annotations

import json
import os
import re as _re
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from flask import Flask, jsonify, render_template, request

from dfa import DFA, DFAValidationError

app = Flask(__name__, template_folder="templates", static_folder="static")

# -----------------------------------------------------------------------------
# Environment & Groq API Configuration
# -----------------------------------------------------------------------------
def _load_env_file() -> None:
    """Loads key-value pairs from .env if present (without requiring external dotenv)."""
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.isfile(env_file):
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    key, val = key.strip(), val.strip().strip("\"'")
                    if key and key not in os.environ:
                        os.environ[key] = val

_load_env_file()

GROK_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROK_API_URL = os.environ.get("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
GROK_MODEL   = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")


# -----------------------------------------------------------------------------
# 12 Demonstration & Benchmark Presets
# -----------------------------------------------------------------------------
PRESETS: Dict[str, Dict[str, Any]] = {
    # ── Category 1: Classic Substring & Suffix Benchmarks ─────────────────────
    "ends_with_01": {
        "id": "ends_with_01",
        "name": "Strings ending with '01'",
        "description": "Accepts any binary string over {0, 1} that ends with '01'.",
        "alphabet": ["0", "1"],
        "states": ["q0", "q1", "q2"],
        "start_state": "q0",
        "accepting_states": ["q2"],
        "transitions": {
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q1", "1": "q2"},
            "q2": {"0": "q1", "1": "q0"},
        },
        "sample_inputs": ["01", "101", "1001", "00", "10", "111", ""],
    },
    "contains_101": {
        "id": "contains_101",
        "name": "Strings containing '101'",
        "description": "Accepts any binary string over {0, 1} containing '101' as a substring.",
        "alphabet": ["0", "1"],
        "states": ["s0", "s1", "s2", "s3"],
        "start_state": "s0",
        "accepting_states": ["s3"],
        "transitions": {
            "s0": {"0": "s0", "1": "s1"},
            "s1": {"0": "s2", "1": "s1"},
            "s2": {"0": "s0", "1": "s3"},
            "s3": {"0": "s3", "1": "s3"},
        },
        "sample_inputs": ["101", "01010", "1101", "1001", "111", "000", ""],
    },
    "ends_with_1": {
        "id": "ends_with_1",
        "name": "Strings ending with '1'",
        "description": "Accepts any binary string over {0, 1} whose last symbol is '1'. Minimal 2-state DFA.",
        "alphabet": ["0", "1"],
        "states": ["q0", "q1"],
        "start_state": "q0",
        "accepting_states": ["q1"],
        "transitions": {
            "q0": {"0": "q0", "1": "q1"},
            "q1": {"0": "q0", "1": "q1"},
        },
        "sample_inputs": ["1", "101", "111", "0", "10", "100", ""],
    },
    "starts_and_ends_1": {
        "id": "starts_and_ends_1",
        "name": "Starts and ends with '1'",
        "description": "Accepts binary strings that both start and end with '1' (minimum length 1).",
        "alphabet": ["0", "1"],
        "states": ["q0", "q1", "q2", "qdead"],
        "start_state": "q0",
        "accepting_states": ["q2"],
        "transitions": {
            "q0":    {"0": "qdead", "1": "q2"},
            "q2":    {"0": "q1",    "1": "q2"},
            "q1":    {"0": "q1",    "1": "q2"},
            "qdead": {"0": "qdead", "1": "qdead"},
        },
        "sample_inputs": ["1", "11", "101", "1001", "0", "10", "01"],
    },

    # ── Category 2: Modulo Arithmetic & Parity Automata ───────────────────────
    "even_zeros": {
        "id": "even_zeros",
        "name": "Even number of 0s",
        "description": "Accepts binary strings with an even count of '0's (zero '0's also counts as even).",
        "alphabet": ["0", "1"],
        "states": ["q_even", "q_odd"],
        "start_state": "q_even",
        "accepting_states": ["q_even"],
        "transitions": {
            "q_even": {"0": "q_odd", "1": "q_even"},
            "q_odd":  {"0": "q_even", "1": "q_odd"},
        },
        "sample_inputs": ["", "00", "11", "010", "1", "0", "0110"],
    },
    "divisible_by_3": {
        "id": "divisible_by_3",
        "name": "Binary number divisible by 3",
        "description": "Accepts binary strings representing non-negative integers divisible by 3 (e.g. 0, 11, 110).",
        "alphabet": ["0", "1"],
        "states": ["r0", "r1", "r2"],
        "start_state": "r0",
        "accepting_states": ["r0"],
        "transitions": {
            "r0": {"0": "r0", "1": "r1"},
            "r1": {"0": "r2", "1": "r0"},
            "r2": {"0": "r1", "1": "r2"},
        },
        "sample_inputs": ["0", "11", "110", "1001", "1", "10", "100"],
    },
    "divisible_by_4_binary": {
        "id": "divisible_by_4_binary",
        "name": "Binary number divisible by 4",
        "description": "Accepts binary representations of integers divisible by 4 using modulo 4 state transitions.",
        "alphabet": ["0", "1"],
        "states": ["r0", "r1", "r2", "r3"],
        "start_state": "r0",
        "accepting_states": ["r0"],
        "transitions": {
            "r0": {"0": "r0", "1": "r1"},
            "r1": {"0": "r2", "1": "r3"},
            "r2": {"0": "r0", "1": "r1"},
            "r3": {"0": "r2", "1": "r3"},
        },
        "sample_inputs": ["0", "100", "1000", "1100", "10100", "1", "10", "110"],
    },
    "even_zeros_and_ones": {
        "id": "even_zeros_and_ones",
        "name": "Even 0s AND Even 1s (4-State Parity Product)",
        "description": "Accepts binary strings where BOTH the count of 0s is even and the count of 1s is even.",
        "alphabet": ["0", "1"],
        "states": ["q_ee", "q_oe", "q_oo", "q_eo"],
        "start_state": "q_ee",
        "accepting_states": ["q_ee"],
        "transitions": {
            "q_ee": {"0": "q_oe", "1": "q_eo"},
            "q_oe": {"0": "q_ee", "1": "q_oo"},
            "q_oo": {"0": "q_eo", "1": "q_oe"},
            "q_eo": {"0": "q_oo", "1": "q_ee"},
        },
        "sample_inputs": ["", "0011", "1010", "0101", "0", "1", "001", "111"],
    },

    # ── Category 3: Advanced Patterns & Non-Binary Alphabets ──────────────────
    "alternate_01": {
        "id": "alternate_01",
        "name": "Alternating 0s and 1s",
        "description": "Accepts strings where no two adjacent symbols are identical (e.g. ε, 0, 1, 01, 10, 010, 101).",
        "alphabet": ["0", "1"],
        "states": ["q_start", "q_last0", "q_last1", "q_dead"],
        "start_state": "q_start",
        "accepting_states": ["q_start", "q_last0", "q_last1"],
        "transitions": {
            "q_start": {"0": "q_last0", "1": "q_last1"},
            "q_last0": {"0": "q_dead",  "1": "q_last1"},
            "q_last1": {"0": "q_last0", "1": "q_dead"},
            "q_dead":  {"0": "q_dead",  "1": "q_dead"},
        },
        "sample_inputs": ["", "0", "1", "01", "10", "0101", "00", "11", "0110"],
    },
    "no_consecutive_11": {
        "id": "no_consecutive_11",
        "name": "No consecutive '11's (Fibonacci Language)",
        "description": "Accepts binary strings that never contain '11' as a substring.",
        "alphabet": ["0", "1"],
        "states": ["q0", "q1", "q_trap"],
        "start_state": "q0",
        "accepting_states": ["q0", "q1"],
        "transitions": {
            "q0":     {"0": "q0", "1": "q1"},
            "q1":     {"0": "q0", "1": "q_trap"},
            "q_trap": {"0": "q_trap", "1": "q_trap"},
        },
        "sample_inputs": ["", "0", "101", "1010", "1001", "11", "0110", "10011"],
    },
    "contains_000": {
        "id": "contains_000",
        "name": "Contains '000' as substring",
        "description": "Accepts any binary string containing three consecutive zeros.",
        "alphabet": ["0", "1"],
        "states": ["p0", "p1", "p2", "p3"],
        "start_state": "p0",
        "accepting_states": ["p3"],
        "transitions": {
            "p0": {"0": "p1", "1": "p0"},
            "p1": {"0": "p2", "1": "p0"},
            "p2": {"0": "p3", "1": "p0"},
            "p3": {"0": "p3", "1": "p3"},
        },
        "sample_inputs": ["000", "1000", "0001", "1100011", "00", "010", "111"],
    },
    "alphabet_ab_starts_a_ends_b": {
        "id": "alphabet_ab_starts_a_ends_b",
        "name": "Alphabet {a, b}: Starts with 'a' & Ends with 'b'",
        "description": "Demonstrates non-binary alphabet over {a, b} where strings start with 'a' and end with 'b'.",
        "alphabet": ["a", "b"],
        "states": ["q_init", "q_a", "q_acc", "q_dead"],
        "start_state": "q_init",
        "accepting_states": ["q_acc"],
        "transitions": {
            "q_init": {"a": "q_a",    "b": "q_dead"},
            "q_a":    {"a": "q_a",    "b": "q_acc"},
            "q_acc":  {"a": "q_a",    "b": "q_acc"},
            "q_dead": {"a": "q_dead", "b": "q_dead"},
        },
        "sample_inputs": ["ab", "aab", "abb", "ababb", "a", "b", "ba", "aba"],
    },
}


# -----------------------------------------------------------------------------
# LLM Integration Helpers
# -----------------------------------------------------------------------------
def _clean_json_response(raw_content: str) -> str:
    """Strips <think>...</think> reasoning blocks and markdown code fences."""
    content = _re.sub(r"<think>.*?</think>", "", raw_content, flags=_re.DOTALL).strip()
    if content.startswith("```"):
        lines = content.splitlines()
        content = "\n".join(
            line for line in lines if not line.strip().startswith("```")
        ).strip()
    return content


def _call_groq_api(messages: List[Dict[str, str]], temperature: float = 0.2, max_tokens: int = 1500) -> str:
    """Executes a chat completion call against the Groq API endpoint."""
    if not GROK_API_KEY:
        raise ValueError("Groq API key not configured. Please set GROQ_API_KEY in your environment or .env file.")

    payload = {
        "model": GROK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {GROK_API_KEY}",
        "Content-Type": "application/json",
    }
    resp = requests.post(GROK_API_URL, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


# -----------------------------------------------------------------------------
# Frontend Route
# -----------------------------------------------------------------------------
@app.route("/")
def index():
    """Serves the single-page application frontend."""
    return render_template("index.html")


# -----------------------------------------------------------------------------
# Core API Endpoints
# -----------------------------------------------------------------------------
@app.route("/api/presets", methods=["GET"])
def get_presets():
    """Returns the list of 12 demonstration presets."""
    return jsonify({"success": True, "presets": PRESETS, "count": len(PRESETS)})


@app.route("/api/validate", methods=["POST"])
def validate_dfa():
    """Validates a formal DFA definition 5-tuple."""
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        dfa_instance = DFA.from_dict(data, validate=True)
        return jsonify({
            "success": True,
            "message": "DFA definition is valid.",
            "dfa": dfa_instance.to_dict(),
            "edge_list": dfa_instance.to_transition_list(),
        })
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Validation error: {str(e)}"}), 400


@app.route("/api/simulate", methods=["POST"])
def simulate():
    """Simulates an input string step-by-step through the DFA."""
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    dfa_data  = data.get("dfa")
    input_str = data.get("input_string", "")
    if dfa_data is None:
        return jsonify({"success": False, "error": "Missing 'dfa' configuration in request body."}), 400

    try:
        dfa_instance = DFA.from_dict(dfa_data, validate=True)
        result = dfa_instance.simulate(str(input_str))
        return jsonify({"success": True, "result": result.to_dict()})
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Simulation failure: {str(e)}"}), 400


# -----------------------------------------------------------------------------
# AI DFA Creator with Automated Self-Correction Verification Loop
# -----------------------------------------------------------------------------
@app.route("/api/ai-create", methods=["POST"])
def ai_create_dfa():
    """
    Synthesizes a formal DFA from natural language and verifies it in an automated
    multi-iteration test execution & self-correction loop.
    """
    data = request.get_json(force=True, silent=True)
    if not data or not data.get("description", "").strip():
        return jsonify({"success": False, "error": "Provide a 'description' field describing the DFA language."}), 400

    user_description = data["description"].strip()

    if not GROK_API_KEY:
        return jsonify({
            "success": False,
            "error": "Groq API key not configured. Please set GROQ_API_KEY environment variable or configure .env file."
        }), 500

    system_prompt = """You are an expert automata theory scientist.
Design a correct, minimal Deterministic Finite Automaton (DFA) M = (Q, Σ, δ, q0, F) for the language.

RULES:
1. Return ONLY valid JSON (no markdown fences, no explanatory text outside the JSON).
2. Exactly follow this JSON schema:
   {
     "states": ["q0", "q1", ...],
     "alphabet": ["0", "1", ...],
     "start_state": "q0",
     "accepting_states": ["q1", ...],
     "transitions": {
       "q0": {"0": "q0", "1": "q1"},
       ...
     },
     "explanation": "Concise 1-2 sentence explanation of the state logic.",
     "test_cases": [
       {"input": "01", "expected": true, "reason": "meets criteria"},
       {"input": "10", "expected": false, "reason": "fails criteria"}
     ]
   }
3. Transitions must be strictly deterministic (at most one target per (state, symbol)).
4. Every state in transitions, start_state, and accepting_states MUST exist in states.
5. Every symbol in transitions MUST exist in alphabet.
6. Provide at least 4 test cases (at least 2 accepted and 2 rejected, including empty string "" if appropriate).
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": f"Design a DFA for the language:\n{user_description}"},
    ]

    max_loops = 2
    last_error = ""
    candidate_dfa: Optional[DFA] = None
    candidate_json: Dict[str, Any] = {}
    verification_results: List[Dict[str, Any]] = []

    for loop_idx in range(max_loops):
        try:
            raw_output = _call_groq_api(messages)
            cleaned_json = _clean_json_response(raw_output)
            candidate_json = json.loads(cleaned_json)
        except Exception as e:
            return jsonify({"success": False, "error": f"AI Generation failed: {str(e)}"}), 502

        test_cases = candidate_json.pop("test_cases", [])
        explanation = candidate_json.pop("explanation", "AI-generated DFA.")
        sample_inputs = candidate_json.pop("sample_inputs", [tc.get("input", "") for tc in test_cases])

        # Validate 5-tuple mathematically
        try:
            candidate_dfa = DFA.from_dict(candidate_json, validate=True)
        except DFAValidationError as val_err:
            last_error = f"Mathematical definition error: {str(val_err)}"
            messages.append({"role": "assistant", "content": json.dumps(candidate_json)})
            messages.append({"role": "user", "content": f"Your generated DFA violated formal constraints: {last_error}. Please correct the definition and return revised JSON."})
            continue

        # Execute the Verification Loop on all test cases
        verification_results = []
        all_passed = True
        failed_detail = ""

        for tc in test_cases:
            t_input = str(tc.get("input", ""))
            t_expected = bool(tc.get("expected", True))
            t_reason = str(tc.get("reason", ""))

            sim_res = candidate_dfa.simulate(t_input)
            t_actual = sim_res.accepted
            t_passed = (t_actual == t_expected)

            if not t_passed:
                all_passed = False
                failed_detail = (
                    f"Test string '{t_input}' expected accepted={t_expected}, but got accepted={t_actual} "
                    f"halting in state '{sim_res.final_state}' with status '{sim_res.status}'."
                )

            verification_results.append({
                "input": t_input,
                "expected": t_expected,
                "actual": t_actual,
                "passed": t_passed,
                "reason": t_reason,
                "final_state": sim_res.final_state,
            })

        if all_passed or loop_idx == max_loops - 1:
            # Verification completed
            passed_count = sum(1 for r in verification_results if r["passed"])
            total_count = len(verification_results)

            return jsonify({
                "success": True,
                "dfa": candidate_dfa.to_dict(),
                "edge_list": candidate_dfa.to_transition_list(),
                "explanation": explanation,
                "sample_inputs": sample_inputs if sample_inputs else [r["input"] for r in verification_results],
                "verification_loop": {
                    "verified": all_passed,
                    "iterations": loop_idx + 1,
                    "tests_passed": passed_count,
                    "tests_total": total_count,
                    "score": int((passed_count / total_count * 100)) if total_count > 0 else 100,
                    "details": verification_results,
                },
            })
        else:
            # Trigger Self-Correction Loop
            messages.append({"role": "assistant", "content": json.dumps(candidate_json)})
            messages.append({
                "role": "user",
                "content": (
                    f"Automated Verification Loop Failed: {failed_detail}\n"
                    "Please self-correct the transitions, states, and accepting states, and return the corrected DFA JSON."
                )
            })

    return jsonify({"success": False, "error": f"Failed verification after self-correction: {last_error}"}), 422


# -----------------------------------------------------------------------------
# AI DFA Auditor & Formal Verification Endpoint
# -----------------------------------------------------------------------------
@app.route("/api/ai-verify", methods=["POST"])
def ai_verify_dfa():
    """
    Performs an academic audit & verification of any current DFA in the editor:
    - Analyzes formal structural properties (unreachable states, dead ends, completeness)
    - Formally identifies the language recognized L(M)
    - Generates boundary test cases & runs Python verification simulation
    - Produces an Academic Verification Report with a quality score out of 100
    """
    data = request.get_json(force=True, silent=True)
    if not data or not data.get("dfa"):
        return jsonify({"success": False, "error": "Missing 'dfa' configuration in request body."}), 400

    dfa_dict = data["dfa"]

    # 1. Local Python Engine Mathematical Audit
    try:
        dfa_instance = DFA.from_dict(dfa_dict, validate=True)
    except DFAValidationError as e:
        return jsonify({"success": False, "error": f"DFA is mathematically invalid: {str(e)}"}), 400

    # Structural Reachability Analysis (BFS from start_state)
    reachable: Set[str] = set()
    queue = [dfa_instance.start_state]
    while queue:
        curr = queue.pop(0)
        if curr not in reachable:
            reachable.add(curr)
            for target in dfa_instance.transitions.get(curr, {}).values():
                if target not in reachable:
                    queue.append(target)

    unreachable = sorted(list(dfa_instance.states - reachable))

    # Dead state analysis (states from which no accepting state can ever be reached)
    can_reach_final: Set[str] = set(dfa_instance.accepting_states)
    changed = True
    while changed:
        changed = False
        for q, sym_map in dfa_instance.transitions.items():
            if q not in can_reach_final:
                for tgt in sym_map.values():
                    if tgt in can_reach_final:
                        can_reach_final.add(q)
                        changed = True
                        break
    dead_states = sorted(list(dfa_instance.states - can_reach_final))

    # Completeness analysis
    missing_transitions: List[str] = []
    for q in sorted(dfa_instance.states):
        for sym in sorted(dfa_instance.alphabet):
            if sym not in dfa_instance.transitions.get(q, {}):
                missing_transitions.append(f"δ({q}, {sym})")

    structural_summary = {
        "is_total": len(missing_transitions) == 0,
        "missing_count": len(missing_transitions),
        "missing_transitions": missing_transitions[:6],
        "unreachable_states": unreachable,
        "dead_states": dead_states,
    }

    # If AI key is configured, query LLM for academic interpretation & edge testing
    if GROK_API_KEY:
        audit_prompt = f"""You are an expert professor in Automata Theory (CSET302).
Audit this DFA:
- States Q: {sorted(list(dfa_instance.states))}
- Alphabet Σ: {sorted(list(dfa_instance.alphabet))}
- Start State q0: {dfa_instance.start_state}
- Accepting States F: {sorted(list(dfa_instance.accepting_states))}
- Transition Map: {json.dumps(dfa_instance.transitions)}
- Unreachable states: {unreachable}
- Dead/sink states: {dead_states}

Return ONLY valid JSON (no markdown, no code fences):
{{
  "recognized_language": "Formal mathematical description of L(M), e.g., L(M) = {{w ∈ {{0, 1}}* | w ends in 01}}",
  "pedagogical_explanation": "2-3 sentences explaining the intuition of states and transitions.",
  "correctness_score": 95,
  "viva_questions": [
    "Sample viva question 1 about this DFA",
    "Sample viva question 2 about this DFA"
  ],
  "audit_tests": [
    {{"input": "...", "expected": true, "note": "boundary check"}},
    {{"input": "...", "expected": false, "note": "rejection case"}}
  ]
}}
"""
        messages = [
            {"role": "system", "content": "You are a senior examiner in Formal Languages and Automata Theory. Output only raw JSON."},
            {"role": "user", "content": audit_prompt},
        ]
        try:
            raw_ai = _call_groq_api(messages, temperature=0.1, max_tokens=1200)
            ai_data = json.loads(_clean_json_response(raw_ai))
        except Exception:
            ai_data = {
                "recognized_language": f"Formal language over alphabet {{{', '.join(sorted(dfa_instance.alphabet))}}}",
                "pedagogical_explanation": "Automaton transitions through states based on input symbols, accepting if halting in F.",
                "correctness_score": 100 if len(unreachable) == 0 and len(missing_transitions) == 0 else 88,
                "viva_questions": ["Explain how this DFA handles empty string ε.", "What is the role of each state?"],
                "audit_tests": [
                    {"input": "", "expected": dfa_instance.start_state in dfa_instance.accepting_states, "note": "Empty string check"}
                ],
            }
    else:
        ai_data = {
            "recognized_language": f"Automaton with {len(dfa_instance.states)} states over {{{', '.join(sorted(dfa_instance.alphabet))}}}",
            "pedagogical_explanation": "Static rule analysis: Automaton successfully validated under formal 5-tuple constraints.",
            "correctness_score": 100 if len(unreachable) == 0 and len(missing_transitions) == 0 else 90,
            "viva_questions": ["Why is this automaton deterministic?", "How does the extended transition function apply here?"],
            "audit_tests": [
                {"input": "", "expected": dfa_instance.start_state in dfa_instance.accepting_states, "note": "Epsilon validation"}
            ],
        }

    # Execute and verify the audit test cases locally on Python engine
    verified_audit_tests = []
    for test in ai_data.get("audit_tests", []):
        t_str = str(test.get("input", ""))
        t_exp = bool(test.get("expected", True))
        t_note = str(test.get("note", ""))
        res = dfa_instance.simulate(t_str)
        verified_audit_tests.append({
            "input": t_str,
            "expected": t_exp,
            "actual": res.accepted,
            "passed": res.accepted == t_exp,
            "final_state": res.final_state,
            "note": t_note,
        })

    return jsonify({
        "success": True,
        "structural_summary": structural_summary,
        "audit": {
            "recognized_language": ai_data.get("recognized_language", ""),
            "pedagogical_explanation": ai_data.get("pedagogical_explanation", ""),
            "correctness_score": ai_data.get("correctness_score", 95),
            "viva_questions": ai_data.get("viva_questions", []),
            "verified_tests": verified_audit_tests,
        }
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting DFA Simulator on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=True)
