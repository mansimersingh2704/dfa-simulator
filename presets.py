"""
DFA Simulator Demonstration Presets
====================================
Canonical benchmark automata across classical categories.
"""

from __future__ import annotations

from typing import Any, Dict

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
