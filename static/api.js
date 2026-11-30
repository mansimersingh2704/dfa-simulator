/**
 * Client API Layer (CSET302)
 * ==========================
 * Fetch wrappers for Flask REST endpoints with graceful offline fallback to JSAutomataEngine.
 */

import { JSAutomataEngine } from './engine.js';

const OFFLINE_FALLBACK_PRESETS = {
  ends_with_01: {
    id: 'ends_with_01',
    name: "Strings ending with '01'",
    description: "Accepts any binary string over {0, 1} that ends with '01'.",
    alphabet: ['0', '1'],
    states: ['q0', 'q1', 'q2'],
    start_state: 'q0',
    accepting_states: ['q2'],
    transitions: {
      q0: { '0': 'q1', '1': 'q0' },
      q1: { '0': 'q1', '1': 'q2' },
      q2: { '0': 'q1', '1': 'q0' }
    },
    sample_inputs: ['01', '101', '1001', '00', '10', '111', '']
  },
  even_zeros: {
    id: 'even_zeros',
    name: 'Even number of 0s',
    description: "Accepts any binary string over {0, 1} with an even count of '0's.",
    alphabet: ['0', '1'],
    states: ['q_even', 'q_odd'],
    start_state: 'q_even',
    accepting_states: ['q_even'],
    transitions: {
      q_even: { '0': 'q_odd', '1': 'q_even' },
      q_odd: { '0': 'q_even', '1': 'q_odd' }
    },
    sample_inputs: ['', '00', '11', '010', '1', '0']
  }
};

let isOnline = true;

export function getConnectivityStatus() {
  return isOnline;
}

export function setConnectivityStatus(status) {
  isOnline = status;
  const pill = document.getElementById('engine-status');
  const text = document.getElementById('engine-status-text');
  if (!pill || !text) return;
  if (isOnline) {
    pill.className = 'status-pill online';
    text.textContent = 'Backend Connected';
  } else {
    pill.className = 'status-pill offline';
    text.textContent = 'Offline (Client Mode)';
  }
}

async function apiPost(endpoint, payload) {
  if (isOnline) {
    try {
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await resp.json().catch(() => null);
      if (resp.ok && data) {
        return data;
      }
      if (data && data.error) {
        return { success: false, error: data.error };
      }
      return { success: false, error: `Server returned HTTP ${resp.status}` };
    } catch (err) {
      console.warn(`Endpoint ${endpoint} unreachable, falling back to local engine:`, err);
      setConnectivityStatus(false);
    }
  }

  // Offline Engine Fallbacks
  try {
    if (endpoint === '/api/validate') {
      JSAutomataEngine.validate(payload);
      return { success: true, dfa: payload };
    } else if (endpoint === '/api/simulate') {
      const res = JSAutomataEngine.simulate(payload.dfa, payload.input_string);
      return { success: true, result: res };
    }
    return { success: false, error: `Feature (${endpoint}) requires online backend connection.` };
  } catch (err) {
    return { success: false, error: err.message };
  }
}

export async function checkHealth() {
  try {
    const resp = await fetch('/health', { method: 'GET' });
    if (resp.ok) {
      setConnectivityStatus(true);
      return true;
    }
  } catch {
    setConnectivityStatus(false);
  }
  return false;
}

export async function loadPresets() {
  try {
    const resp = await fetch('/api/presets', { method: 'GET' });
    if (resp.ok) {
      const data = await resp.json();
      if (data.success && data.presets) {
        setConnectivityStatus(true);
        return data.presets;
      }
    }
  } catch (err) {
    console.warn('Failed to load presets from server, using offline fallback:', err);
  }
  setConnectivityStatus(false);
  return OFFLINE_FALLBACK_PRESETS;
}

export async function validateDFA(dfa) {
  return await apiPost('/api/validate', dfa);
}

export async function simulateDFA(dfa, inputString, includeTrace = true, maxTraceSteps = null) {
  const payload = {
    dfa,
    input_string: inputString,
    include_trace: includeTrace
  };
  if (maxTraceSteps !== null) {
    payload.max_trace_steps = maxTraceSteps;
  }
  return await apiPost('/api/simulate', payload);
}

export async function minimizeDFA(dfa) {
  return await apiPost('/api/minimize', { dfa });
}

export async function completeDFA(dfa) {
  return await apiPost('/api/complete', { dfa });
}

export async function checkEquivalence(dfa1, dfa2) {
  return await apiPost('/api/equivalent', { dfa1, dfa2 });
}

export async function createAIDFA(description) {
  return await apiPost('/api/ai-create', { description });
}

export async function verifyAIDFA(dfa) {
  return await apiPost('/api/ai-verify', { dfa });
}
