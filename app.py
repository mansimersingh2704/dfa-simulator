"""
DFA Simulator — Flask Web Server & REST API
============================================
Course: CSET302 – Automata Theory and Computability
Topic 7: Deterministic Finite Automaton (DFA) String Processing Visualizer

Features:
- Formal 5-tuple DFA validation & simulation endpoints
- Groq AI integration with automated verification & self-correction loop
- High-performance linear algorithms for structural audit (BFS reachability, reverse-graph dead states)
- Configurable limits, rate limiting (Flask-Limiter), and in-memory TTL caching
- Modular Flask App Factory architecture with Blueprints
"""

from __future__ import annotations

import json
import logging
import os
import re as _re
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from flask import Blueprint, Flask, current_app, jsonify, render_template, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from pydantic import ValidationError

from algorithms import are_equivalent, complete, minimize
from cache import TTLCache
from config import Config
from dfa import DFA, DFAValidationError
from presets import PRESETS
from schemas import (
    AICreateRequestSchema,
    AIVerifyRequestSchema,
    DFAOperationRequestSchema,
    DFASchema,
    EquivalentRequestSchema,
    SimulateRequestSchema,
)

# -----------------------------------------------------------------------------
# Structured Logging
# -----------------------------------------------------------------------------
logger = logging.getLogger("dfa_simulator")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# -----------------------------------------------------------------------------
# Rate Limiter & Cache Singletons
# -----------------------------------------------------------------------------
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri=Config.RATELIMIT_STORAGE_URI,
)

ai_create_cache = TTLCache(default_ttl=Config.AI_CACHE_TTL)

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


def _call_groq_api(
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    max_tokens: int = 1500,
    config: Optional[Any] = None,
) -> str:
    """Executes a chat completion call against the Groq API endpoint."""
    if config is not None and hasattr(config, "get"):
        api_key = config.get("GROQ_API_KEY", Config.GROQ_API_KEY)
        api_url = config.get("GROQ_API_URL", Config.GROQ_API_URL)
        model = config.get("GROQ_MODEL", Config.GROQ_MODEL)
    else:
        api_key = getattr(config or Config, "GROQ_API_KEY", Config.GROQ_API_KEY)
        api_url = getattr(config or Config, "GROQ_API_URL", Config.GROQ_API_URL)
        model = getattr(config or Config, "GROQ_MODEL", Config.GROQ_MODEL)

    if not api_key:
        raise ValueError(
            "Groq API key not configured. Please set GROQ_API_KEY in your environment or .env file."
        )

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(api_url, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


# -----------------------------------------------------------------------------
# Blueprints: Core API & AI Endpoints
# -----------------------------------------------------------------------------
api_bp = Blueprint("api", __name__, url_prefix="/api")
ai_bp = Blueprint("ai", __name__, url_prefix="/api")


@api_bp.route("/presets", methods=["GET"])
def get_presets():
    """Returns the list of 12 demonstration presets."""
    return jsonify({"success": True, "presets": PRESETS, "count": len(PRESETS)})


@api_bp.route("/validate", methods=["POST"])
def validate_dfa():
    """Validates a formal DFA definition 5-tuple."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        schema = DFASchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        dfa_instance = DFA.from_dict(schema.to_dict(), validate=True)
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


@api_bp.route("/simulate", methods=["POST"])
def simulate():
    """Simulates an input string step-by-step through the DFA."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = SimulateRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        dfa_instance = DFA.from_dict(req.dfa.to_dict(), validate=True)

        if not req.include_trace:
            # Fast-path simulation using accepts() without trace overhead
            accepted, final_state, status = dfa_instance.accepts(req.input_string)
            if accepted:
                explanation = (
                    f"Accepted: Automaton reached accepting state '{final_state}' (final state ∈ F)."
                )
            elif status == "REJECTED_INVALID_SYMBOL":
                explanation = "Rejected: Input contains symbols outside the alphabet."
            elif status == "REJECTED_MISSING_TRANSITION":
                explanation = f"Rejected: Missing transition from state '{final_state}'."
            else:
                explanation = (
                    f"Rejected: Automaton halted in non-accepting state '{final_state}'."
                )

            return jsonify({
                "success": True,
                "result": {
                    "accepted": accepted,
                    "input_string": req.input_string,
                    "start_state": dfa_instance.start_state,
                    "final_state": final_state,
                    "path": [],
                    "trace": [],
                    "status": status,
                    "explanation": explanation,
                    "consumed_count": len(req.input_string) if status == "ACCEPTED" or status == "REJECTED_NON_FINAL" else 0,
                    "total_count": len(req.input_string),
                    "trace_truncated": False,
                },
            })

        # Full simulation with trace
        result = dfa_instance.simulate(req.input_string)
        res_dict = result.to_dict()

        if req.max_trace_steps is not None and req.max_trace_steps >= 0 and len(res_dict["trace"]) > req.max_trace_steps:
            res_dict["trace"] = res_dict["trace"][:req.max_trace_steps]
            res_dict["path"] = res_dict["path"][:req.max_trace_steps + 1]
            res_dict["trace_truncated"] = True
        else:
            res_dict["trace_truncated"] = False

        return jsonify({"success": True, "result": res_dict})
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Simulation failure: {str(e)}"}), 400


@api_bp.route("/minimize", methods=["POST"])
def api_minimize():
    """Minimizes a DFA using Hopcroft's algorithm."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = DFAOperationRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        dfa_instance = DFA.from_dict(req.dfa.to_dict(), validate=True)
        min_dfa = minimize(dfa_instance)
        return jsonify({
            "success": True,
            "message": "DFA minimized successfully.",
            "dfa": min_dfa.to_dict(),
            "edge_list": min_dfa.to_transition_list(),
            "original_states": len(dfa_instance.states),
            "minimized_states": len(min_dfa.states),
        })
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Minimization error: {str(e)}"}), 400


@api_bp.route("/complete", methods=["POST"])
def api_complete():
    """Completes a DFA by adding a sink state for all missing transitions."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = DFAOperationRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        dfa_instance = DFA.from_dict(req.dfa.to_dict(), validate=True)
        comp_dfa = complete(dfa_instance)
        return jsonify({
            "success": True,
            "message": "DFA completed with sink state successfully.",
            "dfa": comp_dfa.to_dict(),
            "edge_list": comp_dfa.to_transition_list(),
        })
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Completion error: {str(e)}"}), 400


@api_bp.route("/equivalent", methods=["POST"])
def api_equivalent():
    """Tests equivalence of two DFAs via product BFS and returns counterexample if not."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = EquivalentRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        d1 = DFA.from_dict(req.dfa1.to_dict(), validate=True)
        d2 = DFA.from_dict(req.dfa2.to_dict(), validate=True)
        equiv, counterexample = are_equivalent(d1, d2)

        return jsonify({
            "success": True,
            "equivalent": equiv,
            "counterexample": counterexample,
            "message": "DFAs are equivalent." if equiv else f"DFAs are not equivalent. Counterexample: '{counterexample}'.",
        })
    except DFAValidationError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Equivalence check error: {str(e)}"}), 400


@ai_bp.route("/ai-create", methods=["POST"])
@limiter.limit(lambda: current_app.config.get("AI_RATE_LIMIT", "20/minute"))
def ai_create_dfa():
    """Synthesizes a formal DFA from natural language with automated verification."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = AICreateRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    user_description = req.description
    cache_key = user_description.lower().strip()

    # In-memory TTL Cache lookup
    cached = ai_create_cache.get(cache_key)
    if cached is not None:
        logger.info("Serving /api/ai-create response from TTL cache")
        cached_resp = dict(cached)
        cached_resp["cached"] = True
        return jsonify(cached_resp)

    api_key = current_app.config.get("GROQ_API_KEY", "")
    if not api_key:
        return jsonify({
            "success": False,
            "error": "Groq API key not configured. Please set GROQ_API_KEY environment variable or configure .env file.",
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
        {"role": "user", "content": f"Design a DFA for the language:\n{user_description}"},
    ]

    max_loops = 2
    last_error = ""
    candidate_dfa: Optional[DFA] = None
    candidate_json: Dict[str, Any] = {}
    verification_results: List[Dict[str, Any]] = []

    for loop_idx in range(max_loops):
        try:
            raw_output = _call_groq_api(messages, config=current_app.config)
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
            messages.append({
                "role": "user",
                "content": f"Your generated DFA violated formal constraints: {last_error}. Please correct the definition and return revised JSON.",
            })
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
            t_passed = t_actual == t_expected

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
            passed_count = sum(1 for r in verification_results if r["passed"])
            total_count = len(verification_results)

            # Algorithmic Minimality Check
            minimality_info: Optional[Dict[str, Any]] = None
            try:
                min_candidate = minimize(candidate_dfa)
                minimality_info = {
                    "is_minimal": len(min_candidate.states) == len(candidate_dfa.states),
                    "original_states": len(candidate_dfa.states),
                    "minimized_states": len(min_candidate.states),
                }
            except Exception as min_err:
                logger.warning("Minimality check during AI creation encountered error: %s", min_err)

            response_payload = {
                "success": True,
                "dfa": candidate_dfa.to_dict(),
                "edge_list": candidate_dfa.to_transition_list(),
                "explanation": explanation,
                "minimality": minimality_info,
                "sample_inputs": sample_inputs if sample_inputs else [r["input"] for r in verification_results],
                "verification_loop": {
                    "verified": all_passed,
                    "iterations": loop_idx + 1,
                    "tests_passed": passed_count,
                    "tests_total": total_count,
                    "score": int((passed_count / total_count * 100)) if total_count > 0 else 100,
                    "details": verification_results,
                },
            }
            # Cache the result
            ai_create_cache.set(cache_key, response_payload)
            return jsonify(response_payload)
        else:
            messages.append({"role": "assistant", "content": json.dumps(candidate_json)})
            messages.append({
                "role": "user",
                "content": (
                    f"Automated Verification Loop Failed: {failed_detail}\n"
                    "Please self-correct the transitions, states, and accepting states, and return the corrected DFA JSON."
                ),
            })

    return jsonify({"success": False, "error": f"Failed verification after self-correction: {last_error}"}), 422


@ai_bp.route("/ai-verify", methods=["POST"])
@limiter.limit(lambda: current_app.config.get("AI_RATE_LIMIT", "20/minute"))
def ai_verify_dfa():
    """Performs an academic audit & verification of any current DFA in the editor."""
    raw_data = request.get_json(force=True, silent=True)
    if raw_data is None:
        return jsonify({"success": False, "error": "Invalid request body: expected JSON."}), 400

    try:
        req = AIVerifyRequestSchema.model_validate(raw_data)
    except ValidationError as err:
        errors = [e["msg"] for e in err.errors()]
        return jsonify({"success": False, "error": "; ".join(errors)}), 400

    try:
        dfa_instance = DFA.from_dict(req.dfa.to_dict(), validate=True)
    except DFAValidationError as e:
        return jsonify({"success": False, "error": f"DFA is mathematically invalid: {str(e)}"}), 400

    # Structural Reachability & Completeness Analysis using core DFA methods
    reachable = dfa_instance.reachable_states()
    unreachable = sorted(list(dfa_instance.states - reachable))
    dead_states = sorted(list(dfa_instance.dead_states()))
    missing = dfa_instance.missing_transitions()
    missing_formatted = [f"δ({q}, {sym})" for q, sym in missing]

    structural_summary = {
        "is_total": dfa_instance.is_complete(),
        "missing_count": len(missing),
        "missing_transitions": missing_formatted[:6],
        "unreachable_states": unreachable,
        "dead_states": dead_states,
    }

    api_key = current_app.config.get("GROQ_API_KEY", "")
    if api_key:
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
            raw_ai = _call_groq_api(messages, temperature=0.1, max_tokens=1200, config=current_app.config)
            ai_data = json.loads(_clean_json_response(raw_ai))
        except Exception:
            ai_data = {
                "recognized_language": f"Formal language over alphabet {{{', '.join(sorted(dfa_instance.alphabet))}}}",
                "pedagogical_explanation": "Automaton transitions through states based on input symbols, accepting if halting in F.",
                "correctness_score": 100 if len(unreachable) == 0 and len(missing) == 0 else 88,
                "viva_questions": ["Explain how this DFA handles empty string ε.", "What is the role of each state?"],
                "audit_tests": [
                    {"input": "", "expected": dfa_instance.start_state in dfa_instance.accepting_states, "note": "Empty string check"}
                ],
            }
    else:
        ai_data = {
            "recognized_language": f"Automaton with {len(dfa_instance.states)} states over {{{', '.join(sorted(dfa_instance.alphabet))}}}",
            "pedagogical_explanation": "Static rule analysis: Automaton successfully validated under formal 5-tuple constraints.",
            "correctness_score": 100 if len(unreachable) == 0 and len(missing) == 0 else 90,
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
        },
    })


# -----------------------------------------------------------------------------
# Application Factory
# -----------------------------------------------------------------------------
def create_app(config_class: type = Config) -> Flask:
    """Creates and configures a DFA Simulator Flask application instance."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class)

    # Initialize extensions
    limiter.init_app(app)

    # Register Blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(ai_bp)

    # Root route for SPA
    @app.route("/")
    def index():
        return render_template("index.html")

    # Health check endpoint
    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "healthy",
            "service": "dfa-simulator",
            "cache_entries": len(ai_create_cache),
        })

    # Error Handlers
    @app.errorhandler(400)
    def bad_request(e):
        msg = getattr(e, "description", "Bad Request")
        return jsonify({"success": False, "error": msg}), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Endpoint not found."}), 404

    @app.errorhandler(413)
    def payload_too_large(e):
        max_len = app.config.get("MAX_CONTENT_LENGTH", 10485760)
        return jsonify({
            "success": False,
            "error": f"Payload too large. Maximum allowed size is {max_len} bytes.",
        }), 413

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify({
            "success": False,
            "error": f"Rate limit exceeded: {getattr(e, 'description', 'Too many requests')}",
        }), 429

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"Internal server error: {e}", exc_info=True)
        return jsonify({"success": False, "error": "Internal server error."}), 500

    return app


# Root application instance for WSGI / Gunicorn and local development
app = create_app()

# Backward compatibility module-level references
GROQ_API_KEY = Config.GROQ_API_KEY
GROQ_API_URL = Config.GROQ_API_URL
GROQ_MODEL = Config.GROQ_MODEL


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    print(f"Starting DFA Simulator on http://127.0.0.1:{port} (debug={debug_mode})")
    app.run(host="127.0.0.1", port=port, debug=debug_mode)
