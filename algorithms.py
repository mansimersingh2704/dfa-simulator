"""
Formal Automata Algorithms Module
=================================
Pure functional algorithms for Deterministic Finite Automata (DFA):
- Completion (total transition function via sink state)
- Unreachable state elimination
- DFA Minimization (Hopcroft's algorithm)
- Language Equivalence via product BFS with shortest counterexample generation
- Boolean operations via Product Construction: Complement, Union, Intersection

Author: CSET302 Automata Theory & Computability Project Team
Note: This module is strictly pure and has NO Flask or HTTP dependencies.
"""

from __future__ import annotations

from collections import deque
from itertools import product
from typing import Dict, List, Optional, Set, Tuple

from dfa import DFA, DFAValidationError


def complete(dfa: DFA, sink_name: str = "q_sink") -> DFA:
    """Completes a DFA by ensuring every state has a transition for every alphabet symbol.

    If the DFA is already complete, returns a functionally identical copy.
    If incomplete, introduces a rejecting sink (trap) state and routes all
    undefined transitions (as well as all transitions from the sink) to the sink.

    Args:
        dfa: The source DFA.
        sink_name: Default base name for the sink state.

    Returns:
        DFA: A total DFA accepting the exact same language.
    """
    if dfa.is_complete():
        return DFA(
            states=set(dfa.states),
            alphabet=set(dfa.alphabet),
            transitions={q: dict(dfa.transitions.get(q, {})) for q in dfa.states},
            start_state=dfa.start_state,
            accepting_states=set(dfa.accepting_states),
            validate=False,
        )

    # Determine a unique name for the sink state
    actual_sink = sink_name
    counter = 1
    while actual_sink in dfa.states:
        actual_sink = f"{sink_name}_{counter}"
        counter += 1

    new_states = set(dfa.states) | {actual_sink}
    new_transitions: Dict[str, Dict[str, str]] = {
        q: dict(dfa.transitions.get(q, {})) for q in dfa.states
    }
    new_transitions[actual_sink] = {}

    # Route all missing transitions to the sink state
    for q in new_states:
        if q not in new_transitions:
            new_transitions[q] = {}
        for sym in dfa.alphabet:
            if sym not in new_transitions[q]:
                new_transitions[q][sym] = actual_sink

    return DFA(
        states=new_states,
        alphabet=set(dfa.alphabet),
        transitions=new_transitions,
        start_state=dfa.start_state,
        accepting_states=set(dfa.accepting_states),
        validate=False,
    )


def remove_unreachable(dfa: DFA) -> DFA:
    """Eliminates all states unreachable from the start state.

    Args:
        dfa: The source DFA.

    Returns:
        DFA: A pruned DFA containing only reachable states.
    """
    reachable = dfa.reachable_states()
    if not reachable:
        # If start state is invalid or empty, return as is
        return dfa

    new_accepting = set(dfa.accepting_states) & reachable
    new_transitions: Dict[str, Dict[str, str]] = {}

    for q in reachable:
        new_transitions[q] = {}
        for sym, target in dfa.transitions.get(q, {}).items():
            if target in reachable and sym in dfa.alphabet:
                new_transitions[q][sym] = target

    return DFA(
        states=reachable,
        alphabet=set(dfa.alphabet),
        transitions=new_transitions,
        start_state=dfa.start_state,
        accepting_states=new_accepting,
        validate=True,
    )


def minimize(dfa: DFA) -> DFA:
    """Minimizes the DFA using Hopcroft's state partition refinement algorithm.

    The algorithm first removes unreachable states and completes the DFA with
    a sink state if incomplete, guaranteeing a total transition function.
    It then partitions states into equivalence classes of indistinguishable states.

    Args:
        dfa: The source DFA.

    Returns:
        DFA: A canonical minimal DFA accepting the identical language.
    """
    # Step 1: Pre-process: prune unreachable states and ensure total transition function
    d = complete(remove_unreachable(dfa))

    states = list(d.states)
    alphabet = sorted(list(d.alphabet))
    F = set(d.accepting_states)
    non_F = set(d.states) - F

    # Initial partition P: accepting states and non-accepting states
    P: List[Set[str]] = []
    if F:
        P.append(F)
    if non_F:
        P.append(non_F)

    if not P:
        return d

    # Worklist W contains the initial partition blocks
    # To optimize Hopcroft's, initialize W with the smaller of F and non-F if both non-empty
    W: List[Set[str]] = []
    if F and non_F:
        if len(F) <= len(non_F):
            W.append(set(F))
        else:
            W.append(set(non_F))
    else:
        W.append(set(P[0]))

    # Step 2: Hopcroft's partition refinement loop
    while W:
        A = W.pop()
        for c in alphabet:
            # X = set of states that transition into A on symbol c
            X: Set[str] = set()
            for q in states:
                target = d.transitions.get(q, {}).get(c)
                if target is not None and target in A:
                    X.add(q)

            if not X:
                continue

            # Check each block Y in partition P
            new_P: List[Set[str]] = []
            for Y in P:
                intersection = Y & X
                difference = Y - X

                if intersection and difference:
                    new_P.append(intersection)
                    new_P.append(difference)

                    # Update worklist W
                    if Y in W:
                        W.remove(Y)
                        W.append(intersection)
                        W.append(difference)
                    else:
                        if len(intersection) <= len(difference):
                            W.append(intersection)
                        else:
                            W.append(difference)
                else:
                    new_P.append(Y)
            P = new_P

    # Step 3: Construct the minimized DFA from equivalence classes
    # Sort blocks deterministically
    sorted_blocks = sorted([sorted(list(block)) for block in P])

    # Assign canonical names to blocks
    state_to_block_name: Dict[str, str] = {}
    block_names: List[str] = []
    new_start_state = ""
    new_accepting_states: Set[str] = set()

    for idx, block in enumerate(sorted_blocks):
        # Choose representative name: prefer start_state if present, or deterministic q_min_X
        if d.start_state in block:
            name = d.start_state
            new_start_state = name
        else:
            name = block[0]
            # Ensure name uniqueness
            if name == d.start_state:
                name = f"{block[0]}_{idx}"

        block_names.append(name)
        for q in block:
            state_to_block_name[q] = name
            if q in d.accepting_states:
                new_accepting_states.add(name)

    # Ensure start state is found
    if not new_start_state:
        new_start_state = state_to_block_name[d.start_state]

    new_states = set(block_names)
    new_transitions: Dict[str, Dict[str, str]] = {name: {} for name in new_states}

    for block in sorted_blocks:
        rep = block[0]
        rep_name = state_to_block_name[rep]
        for c in alphabet:
            target = d.transitions.get(rep, {}).get(c)
            if target is not None:
                new_transitions[rep_name][c] = state_to_block_name[target]

    return DFA(
        states=new_states,
        alphabet=set(alphabet),
        transitions=new_transitions,
        start_state=new_start_state,
        accepting_states=new_accepting_states,
        validate=True,
    )


def are_equivalent(dfa1: DFA, dfa2: DFA) -> Tuple[bool, Optional[str]]:
    """Determines whether two DFAs accept the exact same regular language.

    Performs a breadth-first search (BFS) on the product automaton state space
    Q1 × Q2 starting at (q0_1, q0_2). If any reachable pair (s1, s2) has asymmetric
    acceptance (one is accepting while the other is not), returns False and the
    shortest witness counterexample string.

    Args:
        dfa1: First DFA.
        dfa2: Second DFA.

    Returns:
        (equivalent, counterexample):
            - (True, None) if L(dfa1) == L(dfa2)
            - (False, witness_string) if languages differ.
    """
    # Shared alphabet
    common_alphabet = sorted(list(dfa1.alphabet | dfa2.alphabet))

    # Complete both DFAs over the common alphabet
    d1 = complete(remove_unreachable(dfa1))
    d2 = complete(remove_unreachable(dfa2))

    # Expand transitions if either DFA was missing symbols from the union alphabet
    for d in (d1, d2):
        if set(d.alphabet) != set(common_alphabet):
            d.alphabet = set(common_alphabet)
            # Re-complete with the expanded alphabet
            d = complete(d)

    start_pair = (d1.start_state, d2.start_state)
    queue: deque[Tuple[str, str, str]] = deque([(d1.start_state, d2.start_state, "")])
    visited: Set[Tuple[str, str]] = {start_pair}

    while queue:
        s1, s2, path = queue.popleft()

        is_acc1 = s1 in d1.accepting_states
        is_acc2 = s2 in d2.accepting_states

        if is_acc1 != is_acc2:
            return (False, path)

        for sym in common_alphabet:
            next_s1 = d1.transitions.get(s1, {}).get(sym)
            next_s2 = d2.transitions.get(s2, {}).get(sym)

            if next_s1 is None or next_s2 is None:
                continue

            pair = (next_s1, next_s2)
            if pair not in visited:
                visited.add(pair)
                queue.append((next_s1, next_s2, path + sym))

    return (True, None)


def complement(dfa: DFA) -> DFA:
    r"""Constructs the complement DFA M' such that L(M') = Σ* \ L(M).

    The DFA is first completed so that missing transitions do not cause
    unintended language truncation.
    """
    d = complete(remove_unreachable(dfa))
    new_accepting = set(d.states) - set(d.accepting_states)

    return DFA(
        states=set(d.states),
        alphabet=set(d.alphabet),
        transitions={q: dict(d.transitions[q]) for q in d.states},
        start_state=d.start_state,
        accepting_states=new_accepting,
        validate=True,
    )


def union(dfa1: DFA, dfa2: DFA) -> DFA:
    """Constructs the union DFA M = M1 ∪ M2 via Cartesian product construction."""
    return _product_construction(dfa1, dfa2, mode="union")


def intersection(dfa1: DFA, dfa2: DFA) -> DFA:
    """Constructs the intersection DFA M = M1 ∩ M2 via Cartesian product construction."""
    return _product_construction(dfa1, dfa2, mode="intersection")


def _product_construction(dfa1: DFA, dfa2: DFA, mode: str = "intersection") -> DFA:
    """Performs product construction for union or intersection of two DFAs."""
    common_alphabet = sorted(list(dfa1.alphabet | dfa2.alphabet))
    d1 = complete(remove_unreachable(dfa1))
    d2 = complete(remove_unreachable(dfa2))

    # Expand alphabet if necessary
    if set(d1.alphabet) != set(common_alphabet):
        d1.alphabet = set(common_alphabet)
        d1 = complete(d1)
    if set(d2.alphabet) != set(common_alphabet):
        d2.alphabet = set(common_alphabet)
        d2 = complete(d2)

    def pair_name(p1: str, p2: str) -> str:
        return f"{p1}_{p2}"

    # BFS from start pair to only build reachable product states
    start_pair = (d1.start_state, d2.start_state)
    start_name = pair_name(*start_pair)

    visited: Set[Tuple[str, str]] = {start_pair}
    queue = deque([start_pair])

    new_states: Set[str] = {start_name}
    new_accepting: Set[str] = set()
    new_transitions: Dict[str, Dict[str, str]] = {start_name: {}}

    while queue:
        p1, p2 = queue.popleft()
        curr_name = pair_name(p1, p2)

        is_acc1 = p1 in d1.accepting_states
        is_acc2 = p2 in d2.accepting_states

        if mode == "union" and (is_acc1 or is_acc2):
            new_accepting.add(curr_name)
        elif mode == "intersection" and (is_acc1 and is_acc2):
            new_accepting.add(curr_name)

        if curr_name not in new_transitions:
            new_transitions[curr_name] = {}

        for sym in common_alphabet:
            n1 = d1.transitions[p1][sym]
            n2 = d2.transitions[p2][sym]
            next_pair = (n1, n2)
            next_name = pair_name(n1, n2)

            new_transitions[curr_name][sym] = next_name
            if next_pair not in visited:
                visited.add(next_pair)
                new_states.add(next_name)
                queue.append(next_pair)

    return DFA(
        states=new_states,
        alphabet=set(common_alphabet),
        transitions=new_transitions,
        start_state=start_name,
        accepting_states=new_accepting,
        validate=True,
    )
