/**
 * Client-Side Automata Engine (CSET302)
 * =====================================
 * Pure JavaScript formal DFA validator and step-by-step simulation engine.
 * Symmetrical to Python core engine in dfa.py.
 */

export class JSAutomataEngine {
  /**
   * Validates formal DFA 5-tuple constraints: M = (Q, Σ, δ, q0, F).
   */
  static validate(dfa) {
    if (!dfa.states || dfa.states.length === 0) {
      throw new Error('State set Q must be non-empty.');
    }
    if (!dfa.alphabet || dfa.alphabet.length === 0) {
      throw new Error('Alphabet Σ must be non-empty.');
    }
    for (const sym of dfa.alphabet) {
      if (sym === '') {
        throw new Error('Alphabet symbols cannot be empty strings.');
      }
    }
    if (!dfa.start_state) {
      throw new Error('Start state q0 must be specified.');
    }
    if (!dfa.states.includes(dfa.start_state)) {
      throw new Error(`Start state '${dfa.start_state}' is not in the set of states Q: [${dfa.states.join(', ')}].`);
    }

    const acceptingStates = dfa.accepting_states || [];
    const invalidFinal = acceptingStates.filter(s => !dfa.states.includes(s));
    if (invalidFinal.length > 0) {
      throw new Error(`Accepting states must be a subset of Q. Invalid states: [${invalidFinal.join(', ')}].`);
    }

    const transitions = dfa.transitions || {};
    for (const [q, transMap] of Object.entries(transitions)) {
      if (!dfa.states.includes(q)) {
        throw new Error(`Transition source state '${q}' does not belong to state set Q.`);
      }
      for (const [sym, target] of Object.entries(transMap)) {
        if (!dfa.alphabet.includes(sym)) {
          throw new Error(`Transition on symbol '${sym}' from state '${q}' uses a symbol not in alphabet Σ.`);
        }
        if (!dfa.states.includes(target)) {
          throw new Error(`Transition destination state '${target}' on symbol '${sym}' from state '${q}' is not in Q.`);
        }
      }
    }
    return true;
  }

  /**
   * Simulates an input string step-by-step through the formal DFA.
   */
  static simulate(dfa, inputStr) {
    this.validate(dfa);
    const input = String(inputStr !== undefined && inputStr !== null ? inputStr : '');
    const alphabet = dfa.alphabet.map(String);
    const acceptingStates = (dfa.accepting_states || []).map(String);

    let currentState = String(dfa.start_state);
    const path = [currentState];
    const trace = [];

    // Empty string (ε) case
    if (input === '') {
      const isAccepted = acceptingStates.includes(currentState);
      return {
        accepted: isAccepted,
        input_string: '',
        start_state: dfa.start_state,
        final_state: currentState,
        path,
        trace,
        status: isAccepted ? 'ACCEPTED' : 'REJECTED_NON_FINAL',
        explanation: isAccepted
          ? `Accepted: Empty string (ε) processed. Automaton remains in start state '${currentState}', which is an accepting state (q0 ∈ F).`
          : `Rejected: Empty string (ε) processed. Automaton remains in start state '${currentState}', which is NOT an accepting state (q0 ∉ F).`,
        consumed_count: 0,
        total_count: 0
      };
    }

    // Process string symbol by symbol
    for (let i = 0; i < input.length; i++) {
      const symbol = input[i];

      // Alphabet validation
      if (!alphabet.includes(symbol)) {
        return {
          accepted: false,
          input_string: input,
          start_state: dfa.start_state,
          final_state: null,
          path,
          trace,
          status: 'REJECTED_INVALID_SYMBOL',
          explanation: `Rejected: Symbol '${symbol}' at position ${i} is invalid. It does not belong to the alphabet Σ = {${alphabet.join(', ')}}.`,
          consumed_count: i,
          total_count: input.length
        };
      }

      // Check transition existence
      const stateTrans = (dfa.transitions && dfa.transitions[currentState]) || {};
      if (!(symbol in stateTrans)) {
        return {
          accepted: false,
          input_string: input,
          start_state: dfa.start_state,
          final_state: currentState,
          path,
          trace,
          status: 'REJECTED_MISSING_TRANSITION',
          explanation: `Rejected: Missing transition δ('${currentState}', '${symbol}'). Automaton halted at position ${i} because no transition is defined.`,
          consumed_count: i,
          total_count: input.length
        };
      }

      const nextState = String(stateTrans[symbol]);
      trace.push({
        step: i + 1,
        from_state: currentState,
        symbol,
        to_state: nextState,
        triple: [currentState, symbol, nextState]
      });
      currentState = nextState;
      path.push(currentState);
    }

    const isAccepted = acceptingStates.includes(currentState);
    return {
      accepted: isAccepted,
      input_string: input,
      start_state: dfa.start_state,
      final_state: currentState,
      path,
      trace,
      status: isAccepted ? 'ACCEPTED' : 'REJECTED_NON_FINAL',
      explanation: isAccepted
        ? `Accepted: Input string consumed completely. Automaton halted in accepting state '${currentState}' (final state ∈ F).`
        : `Rejected: Input string consumed completely, but the automaton halted in state '${currentState}', which is NOT an accepting state (final state ∉ F).`,
      consumed_count: input.length,
      total_count: input.length
    };
  }

  /**
   * Serializes a DFA definition into Graphviz DOT syntax.
   */
  static toDot(dfa) {
    const lines = ['digraph DFA {', '  rankdir=LR;', '  node [fontname="Fira Code, monospace"];', '  edge [fontname="Fira Code, monospace"];'];

    // Accepting states as doublecircle
    const accepting = dfa.accepting_states || [];
    if (accepting.length > 0) {
      lines.push(`  node [shape = doublecircle]; ${accepting.map(s => `"${s}"`).join(' ')};`);
    }

    // Normal states as circle
    lines.push('  node [shape = circle];');

    // Invisible start arrow
    lines.push('  __start [style=invis, shape=point, width=0];');
    lines.push(`  __start -> "${dfa.start_state}" [label="start"];`);

    // Group transitions
    const grouped = {};
    for (const [q, trans] of Object.entries(dfa.transitions || {})) {
      for (const [sym, target] of Object.entries(trans)) {
        const key = `${q}->${target}`;
        if (!grouped[key]) grouped[key] = { from: q, to: target, syms: [] };
        grouped[key].syms.push(sym);
      }
    }

    for (const edge of Object.values(grouped)) {
      const label = edge.syms.sort().join(', ');
      lines.push(`  "${edge.from}" -> "${edge.to}" [label="${label}"];`);
    }

    lines.push('}');
    return lines.join('\n');
  }
}

// Export for Node.js CommonJS test environment if available
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { JSAutomataEngine };
}
