/**
 * AI Integration Module (CSET302)
 * ================================
 * Integrates Groq AI for natural language DFA generation and formal verification audit.
 */

import { createAIDFA, verifyAIDFA } from './api.js';

let lastGeneratedDFA = null;
let onLoadDFACallback = null;

export function setOnLoadDFACallback(cb) {
  onLoadDFACallback = cb;
}

export function initAIModule() {
  const btnCreate = document.getElementById('btn-ai-create');
  const btnLoad = document.getElementById('btn-ai-load');
  const textarea = document.getElementById('ai-description-input');

  // Example prompt chips
  document.querySelectorAll('.ai-example-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const prompt = chip.getAttribute('data-prompt');
      if (textarea && prompt) {
        textarea.value = prompt;
        textarea.focus();
      }
    });
  });

  if (btnCreate) {
    btnCreate.addEventListener('click', handleAICreate);
  }

  if (btnLoad) {
    btnLoad.addEventListener('click', () => {
      if (lastGeneratedDFA && onLoadDFACallback) {
        onLoadDFACallback(lastGeneratedDFA);
        document.getElementById('card-define')?.scrollIntoView({ behavior: 'smooth' });
      }
    });
  }
}

async function handleAICreate() {
  const textarea = document.getElementById('ai-description-input');
  const btnCreate = document.getElementById('btn-ai-create');
  const btnText = document.getElementById('ai-btn-text');
  const spinner = document.getElementById('ai-spinner');
  const resultPanel = document.getElementById('ai-result-panel');
  const errorPanel = document.getElementById('ai-error-panel');
  const errorText = document.getElementById('ai-error-text');

  const desc = textarea ? textarea.value.trim() : '';
  if (!desc) {
    alert('Please enter a natural language description for the DFA.');
    return;
  }

  // Loading state
  if (btnCreate) btnCreate.disabled = true;
  if (btnText) btnText.textContent = '✦ Synthesizing...';
  if (spinner) spinner.classList.remove('hidden');
  if (resultPanel) resultPanel.classList.add('hidden');
  if (errorPanel) errorPanel.classList.add('hidden');

  const resp = await createAIDFA(desc);

  if (btnCreate) btnCreate.disabled = false;
  if (btnText) btnText.textContent = '✦ Generate DFA';
  if (spinner) spinner.classList.add('hidden');

  if (resp.success && resp.dfa) {
    lastGeneratedDFA = resp.dfa;
    renderAIResult(resp);
  } else {
    if (errorPanel && errorText) {
      errorText.textContent = resp.error || 'Failed to generate DFA.';
      errorPanel.classList.remove('hidden');
    }
  }
}

function renderAIResult(resp) {
  const panel = document.getElementById('ai-result-panel');
  const explText = document.getElementById('ai-explanation-text');
  const previewStates = document.getElementById('ai-preview-states');
  const previewAlpha = document.getElementById('ai-preview-alphabet');
  const previewStart = document.getElementById('ai-preview-start');
  const previewAcc = document.getElementById('ai-preview-accepting');
  const chipsContainer = document.getElementById('ai-sample-chips');
  const loopBanner = document.getElementById('ai-verification-loop-banner');
  const vTitle = document.getElementById('ai-v-title');
  const vSubtitle = document.getElementById('ai-v-subtitle');

  if (!panel) return;

  const dfa = resp.dfa;
  if (explText) explText.textContent = resp.explanation || 'AI synthesized automaton.';
  if (previewStates) previewStates.textContent = (dfa.states || []).join(', ');
  if (previewAlpha) previewAlpha.textContent = (dfa.alphabet || []).join(', ');
  if (previewStart) previewStart.textContent = dfa.start_state;
  if (previewAcc) previewAcc.textContent = (dfa.accepting_states || []).join(', ');

  // Verification loop telemetry
  const loop = resp.verification_loop;
  if (loop && loopBanner) {
    loopBanner.classList.remove('hidden');
    if (vTitle) {
      vTitle.textContent = loop.verified
        ? 'Automated Verification Loop Passed'
        : 'Automated Verification Completed';
    }
    let sub = `${loop.tests_passed}/${loop.tests_total} pre-flight test cases verified in Python engine`;
    if (resp.minimality) {
      sub += resp.minimality.is_minimal
        ? ' • Machine is Minimal'
        : ` • Can be minimized (${resp.minimality.minimized_states} states)`;
    }
    if (vSubtitle) vSubtitle.textContent = sub;
  }

  // Sample inputs
  if (chipsContainer) {
    chipsContainer.innerHTML = '';
    const samples = resp.sample_inputs || [];
    samples.forEach(s => {
      const chip = document.createElement('span');
      chip.className = 'sample-chip';
      chip.textContent = s === '' ? 'ε' : s;
      chip.title = `Click to test '${s}'`;
      chip.addEventListener('click', () => {
        if (onLoadDFACallback) {
          onLoadDFACallback(lastGeneratedDFA);
          const inputEl = document.getElementById('sim-input-string');
          if (inputEl) inputEl.value = s;
          document.getElementById('btn-sim-run')?.click();
          document.getElementById('card-simulate')?.scrollIntoView({ behavior: 'smooth' });
        }
      });
      chipsContainer.appendChild(chip);
    });
  }

  panel.classList.remove('hidden');
}
