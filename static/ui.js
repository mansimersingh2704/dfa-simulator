/**
 * User Interface & Event Controller (CSET302)
 * ===========================================
 * Handles DOM binding, form synchronization, tape visualizer, and local simulation playback.
 */

import {
  completeDFA,
  checkEquivalence,
  loadPresets,
  minimizeDFA,
  simulateDFA,
  validateDFA
} from './api.js';
import { autoLayout, requestRedraw, setActiveState, setDFA, setSelectedState, zoomIn, zoomOut, resetZoomPan } from './canvas.js';
import { JSAutomataEngine } from './engine.js';

let presetsData = {};
let currentDFA = {
  states: ['q0', 'q1', 'q2'],
  alphabet: ['0', '1'],
  start_state: 'q0',
  accepting_states: ['q2'],
  transitions: {
    q0: { '0': 'q1', '1': 'q0' },
    q1: { '0': 'q1', '1': 'q2' },
    q2: { '0': 'q1', '1': 'q0' }
  }
};

// Simulation State (computed once, stepped locally)
let simulationState = {
  inputString: '',
  fullResult: null,
  currentStep: 0,
  isPlaying: false,
  playTimer: null,
  speedMs: 650
};

export function getCurrentDFA() {
  return currentDFA;
}

export function setCurrentDFA(dfa) {
  currentDFA = JSON.parse(JSON.stringify(dfa));
  syncDfaToUI();
  setDFA(currentDFA);
  validateCurrentDFA();
  resetSimulation();
}

export async function initUI() {
  setupEventListeners();
  await initPresets();
  syncDfaToUI();
  setDFA(currentDFA);
  autoLayout();
}

async function initPresets() {
  presetsData = await loadPresets();
  const select = document.getElementById('preset-select');
  if (!select) return;

  select.innerHTML = '';
  const entries = Object.entries(presetsData);

  entries.forEach(([key, preset]) => {
    const opt = document.createElement('option');
    opt.value = key;
    opt.textContent = preset.name || key;
    select.appendChild(opt);
  });

  if (entries.length > 0) {
    select.value = 'ends_with_01';
    loadPreset('ends_with_01');
  }
}

export function loadPreset(presetKey) {
  stopAutoPlay();
  const preset = presetsData[presetKey];
  if (!preset) return;

  currentDFA = JSON.parse(JSON.stringify(preset));

  const banner = document.getElementById('preset-info-banner');
  const nameEl = document.getElementById('preset-name');
  const descEl = document.getElementById('preset-desc');
  const chipsEl = document.getElementById('preset-sample-chips');

  if (banner) banner.style.display = 'block';
  if (nameEl) nameEl.textContent = preset.name;
  if (descEl) descEl.textContent = preset.description;

  if (chipsEl) {
    chipsEl.innerHTML = '';
    (preset.sample_inputs || []).forEach(sample => {
      const chip = document.createElement('span');
      chip.className = 'sample-chip';
      chip.textContent = sample === '' ? 'ε' : sample;
      chip.title = `Click to test '${sample}'`;
      chip.addEventListener('click', () => {
        const inputEl = document.getElementById('sim-input-string');
        if (inputEl) inputEl.value = sample;
        runFullSimulation();
      });
      chipsEl.appendChild(chip);
    });
  }

  const firstSample = (preset.sample_inputs && preset.sample_inputs[0] !== undefined)
    ? preset.sample_inputs[0]
    : '';
  const inputEl = document.getElementById('sim-input-string');
  if (inputEl) inputEl.value = firstSample;

  syncDfaToUI();
  setDFA(currentDFA);
  autoLayout();
  validateCurrentDFA();
  runFullSimulation();
}

export function syncDfaToUI() {
  const inputStates = document.getElementById('input-states');
  const inputAlpha = document.getElementById('input-alphabet');
  const inputStart = document.getElementById('input-start-state');
  const inputAcc = document.getElementById('input-accepting-states');

  if (inputStates) inputStates.value = (currentDFA.states || []).join(', ');
  if (inputAlpha) inputAlpha.value = (currentDFA.alphabet || []).join(', ');
  if (inputStart) inputStart.value = currentDFA.start_state || '';
  if (inputAcc) inputAcc.value = (currentDFA.accepting_states || []).join(', ');

  renderTransitionMatrixTable();
  updateEditorSubbarSelects();
}

export function syncUIToDfa() {
  const statesVal = (document.getElementById('input-states')?.value || '').trim();
  const alphaVal = (document.getElementById('input-alphabet')?.value || '').trim();
  const startVal = (document.getElementById('input-start-state')?.value || '').trim();
  const accVal = (document.getElementById('input-accepting-states')?.value || '').trim();

  currentDFA.states = statesVal ? statesVal.split(',').map(s => s.trim()).filter(Boolean) : [];
  currentDFA.alphabet = alphaVal ? alphaVal.split(',').map(s => s.trim()).filter(Boolean) : [];
  currentDFA.start_state = startVal;
  currentDFA.accepting_states = accVal ? accVal.split(',').map(s => s.trim()).filter(Boolean) : [];

  // Read matrix inputs
  const newTransitions = {};
  currentDFA.states.forEach(q => {
    newTransitions[q] = {};
    currentDFA.alphabet.forEach(sym => {
      const cellInput = document.getElementById(`matrix-cell-${q}-${sym}`);
      if (cellInput && cellInput.value.trim()) {
        newTransitions[q][sym] = cellInput.value.trim();
      }
    });
  });
  currentDFA.transitions = newTransitions;

  setDFA(currentDFA);
  validateCurrentDFA();
  resetSimulation();
}

function renderTransitionMatrixTable() {
  const table = document.getElementById('transition-matrix-table');
  if (!table) return;

  const thead = table.querySelector('thead');
  const tbody = table.querySelector('tbody');
  if (!thead || !tbody) return;

  const states = currentDFA.states || [];
  const alphabet = currentDFA.alphabet || [];

  let headerHtml = '<tr><th>State</th>';
  alphabet.forEach(sym => {
    headerHtml += `<th><code>${sym}</code></th>`;
  });
  headerHtml += '</tr>';
  thead.innerHTML = headerHtml;

  let bodyHtml = '';
  states.forEach(q => {
    const isStart = q === currentDFA.start_state;
    const isAcc = (currentDFA.accepting_states || []).includes(q);
    let statePrefix = '';
    if (isStart && isAcc) statePrefix = '→ * ';
    else if (isStart) statePrefix = '→ ';
    else if (isAcc) statePrefix = '* ';

    bodyHtml += `<tr><td><strong>${statePrefix}${q}</strong></td>`;
    alphabet.forEach(sym => {
      const currentVal = (currentDFA.transitions && currentDFA.transitions[q] && currentDFA.transitions[q][sym]) || '';
      bodyHtml += `
        <td>
          <input
            type="text"
            id="matrix-cell-${q}-${sym}"
            class="form-control form-control-sm matrix-input"
            value="${currentVal}"
            placeholder="—"
          />
        </td>
      `;
    });
    bodyHtml += '</tr>';
  });
  tbody.innerHTML = bodyHtml;
}

function updateEditorSubbarSelects() {
  const srcSelect = document.getElementById('trans-source-select');
  const tgtSelect = document.getElementById('trans-target-select');
  if (!srcSelect || !tgtSelect) return;

  const states = currentDFA.states || [];
  let opts = '<option value="">From</option>';
  states.forEach(s => { opts += `<option value="${s}">${s}</option>`; });
  srcSelect.innerHTML = opts;

  let toOpts = '<option value="">To</option>';
  states.forEach(s => { toOpts += `<option value="${s}">${s}</option>`; });
  tgtSelect.innerHTML = toOpts;
}

export async function validateCurrentDFA() {
  const alertBox = document.getElementById('validation-alert');
  const titleEl = document.getElementById('validation-title');
  const msgEl = document.getElementById('validation-message');
  if (!alertBox || !titleEl || !msgEl) return;

  const resp = await validateDFA(currentDFA);
  alertBox.classList.remove('hidden', 'alert-success', 'alert-danger');

  if (resp.success) {
    alertBox.classList.add('alert-success');
    titleEl.textContent = 'DFA Validated Successfully';
    msgEl.textContent = resp.message || 'M = (Q, Σ, δ, q0, F) satisfies formal deterministic constraints.';
  } else {
    alertBox.classList.add('alert-danger');
    titleEl.textContent = 'Formal Validation Error';
    msgEl.textContent = resp.error || 'Automaton definition is incomplete or invalid.';
  }
}

// ---------------------------------------------------------------------------
// Simulation: Local Stepping (Precomputed Trace)
// ---------------------------------------------------------------------------
export async function runFullSimulation() {
  stopAutoPlay();
  const inputEl = document.getElementById('sim-input-string');
  const inputStr = inputEl ? inputEl.value : '';

  simulationState.inputString = inputStr;
  const resp = await simulateDFA(currentDFA, inputStr, true);

  if (resp.success && resp.result) {
    simulationState.fullResult = resp.result;
    simulationState.currentStep = resp.result.trace ? resp.result.trace.length : 0;
    updateSimulationUI();
  } else {
    showSimulationError(resp.error || 'Simulation failed');
  }
}

async function prepareSimulationTraceIfNeeded() {
  const inputEl = document.getElementById('sim-input-string');
  const inputStr = inputEl ? inputEl.value : '';

  if (!simulationState.fullResult || simulationState.inputString !== inputStr) {
    simulationState.inputString = inputStr;
    const resp = await simulateDFA(currentDFA, inputStr, true);
    if (resp.success && resp.result) {
      simulationState.fullResult = resp.result;
      simulationState.currentStep = 0;
    } else {
      showSimulationError(resp.error || 'Simulation failed');
      return false;
    }
  }
  return true;
}

export async function stepSimulationForward() {
  const ready = await prepareSimulationTraceIfNeeded();
  if (!ready || !simulationState.fullResult) return;

  const maxSteps = simulationState.fullResult.trace.length;
  if (simulationState.currentStep < maxSteps) {
    simulationState.currentStep++;
    updateSimulationUI();
  } else {
    stopAutoPlay();
  }
}

export function stepSimulationBackward() {
  stopAutoPlay();
  if (simulationState.currentStep > 0) {
    simulationState.currentStep--;
    updateSimulationUI();
  }
}

export function resetSimulation() {
  stopAutoPlay();
  simulationState.currentStep = 0;
  setActiveState(currentDFA.start_state, null);
  updateSimulationUI();
}

export function toggleAutoPlay() {
  if (simulationState.isPlaying) {
    stopAutoPlay();
  } else {
    startAutoPlay();
  }
}

async function startAutoPlay() {
  const ready = await prepareSimulationTraceIfNeeded();
  if (!ready || !simulationState.fullResult) return;

  const btn = document.getElementById('btn-sim-autoplay');
  const maxSteps = simulationState.fullResult.trace.length;

  if (simulationState.currentStep >= maxSteps) {
    simulationState.currentStep = 0;
    updateSimulationUI();
  }

  simulationState.isPlaying = true;
  if (btn) {
    btn.textContent = '⏸ Pause';
    btn.classList.replace('btn-primary', 'btn-secondary');
  }

  const loop = () => {
    if (!simulationState.isPlaying) return;
    if (simulationState.currentStep < maxSteps) {
      simulationState.currentStep++;
      updateSimulationUI();
      simulationState.playTimer = setTimeout(loop, simulationState.speedMs);
    } else {
      stopAutoPlay();
    }
  };
  simulationState.playTimer = setTimeout(loop, simulationState.speedMs);
}

function stopAutoPlay() {
  simulationState.isPlaying = false;
  if (simulationState.playTimer) clearTimeout(simulationState.playTimer);
  const btn = document.getElementById('btn-sim-autoplay');
  if (btn) {
    btn.textContent = '▶ Auto Play';
    btn.classList.replace('btn-secondary', 'btn-primary');
  }
}

function updateSimulationUI() {
  const res = simulationState.fullResult;
  const step = simulationState.currentStep;
  const inputStr = document.getElementById('sim-input-string')?.value || '';

  renderTape(inputStr, step);

  if (!res) {
    setActiveState(currentDFA.start_state, null);
    return;
  }

  let currentState = res.start_state;
  let activeEdge = null;

  if (step > 0 && res.trace[step - 1]) {
    const lastTrace = res.trace[step - 1];
    currentState = lastTrace.to_state;
    activeEdge = {
      from: lastTrace.from_state,
      to: lastTrace.to_state,
      symbol: lastTrace.symbol
    };
  }

  setActiveState(currentState, activeEdge);

  const banner = document.getElementById('verdict-banner');
  const badgeText = document.getElementById('verdict-badge-text');
  const currStateLabel = document.getElementById('verdict-current-state');
  const counter = document.getElementById('verdict-step-counter');
  const whyText = document.getElementById('why-explanation-text');

  if (currStateLabel) currStateLabel.textContent = currentState || 'None';
  if (counter) counter.textContent = `${step} / ${res.total_count}`;

  const isAtEnd = (step === res.trace.length);

  if (banner && badgeText) {
    banner.className = 'verdict-banner';
    if (isAtEnd) {
      if (res.accepted) {
        banner.classList.add('accepted');
        badgeText.textContent = 'ACCEPTED';
      } else {
        banner.classList.add('rejected');
        badgeText.textContent = 'REJECTED';
      }
    } else {
      banner.classList.add('ready');
      badgeText.textContent = 'SIMULATING';
    }
  }

  if (whyText) {
    if (isAtEnd) {
      whyText.textContent = res.explanation;
    } else if (step === 0) {
      whyText.textContent = `At start state '${res.start_state}'. Ready to consume input string symbols.`;
    } else {
      const currTrace = res.trace[step - 1];
      whyText.textContent = `Step ${step}: Read symbol '${currTrace.symbol}' from '${currTrace.from_state}', transitioned to '${currTrace.to_state}'.`;
    }
  }

  renderTraceTable(res.trace, step);
}

function renderTape(inputStr, currentStep) {
  const tapeContainer = document.getElementById('tape-cells');
  if (!tapeContainer) return;

  if (inputStr === '') {
    tapeContainer.innerHTML = '<div class="tape-cell epsilon active"><span class="cell-idx">ε</span>ε</div>';
    return;
  }

  let html = '';
  for (let i = 0; i < inputStr.length; i++) {
    const sym = inputStr[i];
    let cls = 'tape-cell';
    if (i < currentStep) {
      cls += ' consumed';
    } else if (i === currentStep) {
      cls += ' active';
    }
    html += `
      <div class="${cls}">
        <span class="cell-idx">${i}</span>
        ${sym}
      </div>
    `;
  }
  tapeContainer.innerHTML = html;
}

function renderTraceTable(trace, activeStep) {
  const tbody = document.getElementById('trace-table-body');
  if (!tbody) return;

  if (!trace || trace.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No state transitions executed.</td></tr>';
    return;
  }

  let html = '';
  trace.forEach((rec, i) => {
    const isCurrent = (i + 1 === activeStep);
    const rowStyle = isCurrent ? 'style="background-color: rgba(245, 158, 11, 0.15); font-weight: 600;"' : '';
    html += `
      <tr ${rowStyle}>
        <td>${rec.step}</td>
        <td>${rec.from_state}</td>
        <td><code>${rec.symbol}</code></td>
        <td>${rec.to_state}</td>
        <td><code>δ(${rec.from_state}, ${rec.symbol}) → ${rec.to_state}</code></td>
      </tr>
    `;
  });
  tbody.innerHTML = html;
}

function showSimulationError(msg) {
  const banner = document.getElementById('verdict-banner');
  const badgeText = document.getElementById('verdict-badge-text');
  const whyText = document.getElementById('why-explanation-text');
  if (banner) banner.className = 'verdict-banner rejected';
  if (badgeText) badgeText.textContent = 'ERROR';
  if (whyText) whyText.textContent = `Simulation Error: ${msg}`;
}

// ---------------------------------------------------------------------------
// Toast Notification System
// ---------------------------------------------------------------------------
export function showToast(message, type = 'info', title = '') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;

  const icon = type === 'success' ? '✓' : type === 'error' ? '✕' : type === 'warning' ? '⚠' : 'ℹ';

  toast.innerHTML = `
    <span class="toast-icon">${icon}</span>
    <div class="toast-content">
      ${title ? `<strong class="toast-title">${title}</strong>` : ''}
      <div class="toast-msg">${message.replace(/\n/g, '<br>')}</div>
    </div>
    <button class="toast-close" aria-label="Close">&times;</button>
  `;

  toast.querySelector('.toast-close')?.addEventListener('click', () => {
    toast.classList.add('toast-hide');
    setTimeout(() => toast.remove(), 250);
  });

  container.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('toast-show'));

  setTimeout(() => {
    if (toast.parentNode) {
      toast.classList.remove('toast-show');
      toast.classList.add('toast-hide');
      setTimeout(() => toast.remove(), 250);
    }
  }, 4200);
}

// ---------------------------------------------------------------------------
// Event Listeners Binding
// ---------------------------------------------------------------------------
function setupEventListeners() {
  // Theme toggle
  document.getElementById('theme-toggle')?.addEventListener('click', () => {
    const curr = document.documentElement.getAttribute('data-theme');
    const next = curr === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('dfa_theme', next);
    requestRedraw();
  });

  // Presets
  document.getElementById('btn-load-preset')?.addEventListener('click', () => {
    const select = document.getElementById('preset-select');
    if (select && select.value) loadPreset(select.value);
  });

  // Form buttons
  document.getElementById('btn-sync-definition')?.addEventListener('click', () => {
    syncUIToDfa();
    showToast('DFA definition synced successfully.', 'success');
  });
  document.getElementById('btn-validate')?.addEventListener('click', validateCurrentDFA);

  // Auto Layout & Zoom
  document.getElementById('btn-auto-layout')?.addEventListener('click', () => {
    autoLayout();
    showToast('Graph rearranged circularly.', 'info');
  });
  document.getElementById('btn-zoom-in')?.addEventListener('click', zoomIn);
  document.getElementById('btn-zoom-out')?.addEventListener('click', zoomOut);
  document.getElementById('btn-zoom-reset')?.addEventListener('click', resetZoomPan);

  // Quick Add State & Transition
  document.getElementById('btn-add-state')?.addEventListener('click', () => {
    const input = document.getElementById('new-state-name');
    const name = input ? input.value.trim() : '';
    if (!name) return;
    if (currentDFA.states.includes(name)) {
      showToast(`State '${name}' already exists.`, 'warning');
      return;
    }
    currentDFA.states.push(name);
    if (!currentDFA.transitions[name]) currentDFA.transitions[name] = {};
    if (input) input.value = '';
    syncDfaToUI();
    setDFA(currentDFA);
    validateCurrentDFA();
    showToast(`Added state '${name}'.`, 'success');
  });

  document.getElementById('btn-add-transition')?.addEventListener('click', () => {
    const src = document.getElementById('trans-source-select')?.value;
    const sym = document.getElementById('trans-symbol-input')?.value.trim();
    const tgt = document.getElementById('trans-target-select')?.value;

    if (!src || !sym || !tgt) {
      showToast('Please select source, symbol, and target.', 'warning');
      return;
    }
    if (!currentDFA.alphabet.includes(sym)) {
      currentDFA.alphabet.push(sym);
    }
    if (!currentDFA.transitions[src]) currentDFA.transitions[src] = {};
    currentDFA.transitions[src][sym] = tgt;

    document.getElementById('trans-symbol-input').value = '';
    syncDfaToUI();
    setDFA(currentDFA);
    validateCurrentDFA();
    showToast(`Transition δ(${src}, ${sym}) → ${tgt} added.`, 'success');
  });

  // Simulation Controls
  document.getElementById('btn-sim-run')?.addEventListener('click', runFullSimulation);
  document.getElementById('btn-sim-step')?.addEventListener('click', stepSimulationForward);
  document.getElementById('btn-sim-back')?.addEventListener('click', stepSimulationBackward);
  document.getElementById('btn-sim-reset')?.addEventListener('click', resetSimulation);
  document.getElementById('btn-sim-autoplay')?.addEventListener('click', toggleAutoPlay);

  document.getElementById('sim-input-string')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      runFullSimulation();
    }
  });

  document.getElementById('sim-speed')?.addEventListener('input', e => {
    simulationState.speedMs = parseInt(e.target.value, 10);
  });

  // Global Keyboard Shortcuts
  window.addEventListener('keydown', e => {
    const tag = document.activeElement ? document.activeElement.tagName.toLowerCase() : '';
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

    if (e.code === 'Space') {
      e.preventDefault();
      toggleAutoPlay();
    } else if (e.code === 'ArrowRight') {
      e.preventDefault();
      stepSimulationForward();
    } else if (e.code === 'ArrowLeft') {
      e.preventDefault();
      stepSimulationBackward();
    } else if (e.code === 'KeyR') {
      e.preventDefault();
      resetSimulation();
      showToast('Simulation reset to start state.', 'info');
    }
  });

  // Clear DFA
  document.getElementById('btn-clear-all')?.addEventListener('click', () => {
    if (confirm('Clear the current DFA and reset to minimal state?')) {
      setCurrentDFA({
        states: ['q0'],
        alphabet: ['0', '1'],
        start_state: 'q0',
        accepting_states: [],
        transitions: { q0: {} }
      });
      showToast('Automaton reset to blank canvas.', 'info');
    }
  });

  // Automata Algorithms Buttons
  document.getElementById('btn-minimize')?.addEventListener('click', async () => {
    const resp = await minimizeDFA(currentDFA);
    if (resp.success && resp.dfa) {
      showToast(
        `Reduced from ${resp.original_states} to ${resp.minimized_states} states.`,
        'success',
        'DFA Minimized (Hopcroft)'
      );
      setCurrentDFA(resp.dfa);
      autoLayout();
    } else {
      showToast(resp.error || 'Minimization failed', 'error', 'Minimization Error');
    }
  });

  document.getElementById('btn-complete')?.addEventListener('click', async () => {
    const resp = await completeDFA(currentDFA);
    if (resp.success && resp.dfa) {
      showToast('Added trap/sink state for undefined transitions.', 'success', 'DFA Completed');
      setCurrentDFA(resp.dfa);
      autoLayout();
    } else {
      showToast(resp.error || 'Completion failed', 'error', 'Completion Error');
    }
  });

  document.getElementById('btn-check-equivalence')?.addEventListener('click', async () => {
    const presetKey = prompt(
      `Compare current DFA with a benchmark preset:\n${Object.keys(presetsData).join(', ')}\n\nEnter preset ID:`,
      'ends_with_01'
    );
    if (!presetKey) return;
    const targetPreset = presetsData[presetKey.trim()];
    if (!targetPreset) {
      showToast(`Preset '${presetKey}' not found.`, 'warning');
      return;
    }
    const resp = await checkEquivalence(currentDFA, targetPreset);
    if (resp.success) {
      if (resp.equivalent) {
        showToast(
          `Current DFA accepts the exact same language as '${targetPreset.name}'.`,
          'success',
          'Equivalence Confirmed'
        );
      } else {
        showToast(
          `Counterexample string: "${resp.counterexample || 'ε'}"\nOne machine accepts while the other rejects.`,
          'warning',
          'DFAs Are NOT Equivalent'
        );
      }
    } else {
      showToast(resp.error || 'Equivalence check failed', 'error');
    }
  });

  // Export JSON
  document.getElementById('btn-export-json')?.addEventListener('click', () => {
    const jsonStr = JSON.stringify(currentDFA, null, 2);
    const blob = new Blob([jsonStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${currentDFA.start_state}_dfa.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Downloaded DFA definition as JSON.', 'success');
  });

  // Import JSON
  const fileInput = document.getElementById('import-json-file');
  document.getElementById('btn-import-json')?.addEventListener('click', () => {
    fileInput?.click();
  });

  fileInput?.addEventListener('change', e => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = ev => {
      try {
        const imported = JSON.parse(ev.target.result);
        JSAutomataEngine.validate(imported);
        setCurrentDFA(imported);
        autoLayout();
        showToast('DFA loaded successfully from JSON.', 'success');
      } catch (err) {
        showToast(err.message, 'error', 'Failed to Import JSON');
      }
    };
    reader.readAsText(file);
    fileInput.value = '';
  });

  // Export Graphviz DOT
  document.getElementById('btn-export-dot')?.addEventListener('click', () => {
    const dotStr = JSAutomataEngine.toDot(currentDFA);
    const blob = new Blob([dotStr], { type: 'text/vnd.graphviz' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `dfa.dot`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Downloaded Graphviz (.dot) graph specification.', 'success');
  });
}
