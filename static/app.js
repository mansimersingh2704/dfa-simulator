/**
 * DFA Simulator — Modular Client Application Entry Point (CSET302)
 * =================================================================
 * Orchestrates ES modules:
 * - engine.js: Core formal automata simulation and validation
 * - api.js: REST API communication and offline engine fallback
 * - canvas.js: RequestAnimationFrame graph visualizer with zoom and pan
 * - ui.js: DOM controller and local simulation tape playback
 * - ai.js: Groq AI DFA creation and formal verification loop
 */

import { checkHealth } from './api.js';
import { initCanvas } from './canvas.js';
import { JSAutomataEngine } from './engine.js';
import { initUI, setCurrentDFA } from './ui.js';
import { initAIModule, setOnLoadDFACallback } from './ai.js';

// Backward compatibility export for Node.js test environment
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { JSAutomataEngine };
}

document.addEventListener('DOMContentLoaded', async () => {
  const canvasEl = document.getElementById('dfa-canvas');
  if (canvasEl) {
    initCanvas(canvasEl);
  }

  // Connect AI loaded DFA directly to UI state
  setOnLoadDFACallback(dfa => {
    setCurrentDFA(dfa);
  });

  initAIModule();
  await initUI();

  // Initial health connectivity probe
  await checkHealth();
});
