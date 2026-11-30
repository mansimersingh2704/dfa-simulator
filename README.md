# DFA Simulator (Topic 7) — CSET302

**Course:** CSET302 – Automata Theory and Computability  
**Project Topic 7:** DFA String Processing Visualizer  
**Group Members:**
- Mansimer Singh
- Mayank Raj
- Siddhi Sanap  
**Institution:** Bennett University | School of Computer Science Engineering & Technology (SCSET)  
**Milestone:** Milestone-II Final Demonstration & Source Code Submission  

---

## Overview: What does the simulator do?

The **DFA Simulator** is a complete, interactive, web-based automata laboratory designed for educational demonstration and theoretical validation in formal language theory. 

The application implements the formal 5-tuple specification of a Deterministic Finite Automaton:
$$M = (Q, \Sigma, \delta, q_0, F)$$

It allows students and instructors to:
1. **Define and configure** arbitrary custom DFAs or choose from 12 mathematical presets.
2. **Interact visually** with an HTML5 canvas graph editor that renders states, self-loops, and curved transition edges.
3. **Simulate string processing step-by-step** with a dynamic input tape, animated active states, real-time transition highlighting, and an automated trace history table.
4. **Synthesize DFAs using AI (Groq AI)** from natural language descriptions, complete with automatic mathematical verification by the core Python engine.
5. **Operate offline** with a built-in client-side JavaScript engine that runs symmetrically if the backend is detached.

---

## Supported features: list implemented operations

- **Formal 5-Tuple DFA Creation & Validation:**
  - Dynamic definition of state set $Q$, input alphabet $\Sigma$, start state $q_0 \in Q$, and final states $F \subseteq Q$.
  - Pydantic v2 boundary enforcement with configurable limits (`MAX_STATES`, `MAX_ALPHABET`, `MAX_INPUT_LENGTH`).
  - Strict validation preventing duplicate transitions (guaranteeing determinism).
  - Explicit error handling for unknown symbols, unreachable states, and malformed definitions.
- **Automata Algorithms & Transformations (Pure Engine Layer):**
  - **Hopcroft's DFA Minimization (`⚡ Minimize`):** Minimizes reachable, completed DFAs into a canonical minimum-state machine using state partition refinement.
  - **DFA Completion with Sink State (`🔄 Complete`):** Automatically adds a non-accepting sink/trap state ($q_{\text{sink}}$) with self-loops to make partial transition functions total.
  - **Language Equivalence & Witness Counterexample (`⚖️ Equivalence`):** Product automaton BFS search ($Q_1 \times Q_2$) that verifies $L(M_1) \equiv L(M_2)$ and outputs the shortest distinguishing string if languages differ.
  - **Cartesian Product Boolean Operations:** Pure functional implementations of Complementation ($\Sigma^* \setminus L(M)$), Union ($M_1 \cup M_2$), and Intersection ($M_1 \cap M_2$).
- **Interactive Visual Canvas Graph Editor:**
  - Drag-and-drop state node positioning with persistent layout calculations.
  - Distinct visual representations: incoming start arrow ($\to q_0$), double-ring concentric circles for accepting states ($q \in F$), and active amber highlight for execution state.
  - Curved Bézier arcs for two-way edges and self-loop arcs for recursive transitions.
  - **Full Zoom & Pan:** Mouse wheel zoom centered on cursor, canvas background drag-to-pan, and on-screen zoom toolbar (`🔍 +`, `🔍 -`, `Reset View`).
  - **High-Performance Rendering:** `requestAnimationFrame` loop with dirty-flag checking (only redraws on state or layout changes).
  - Automatic circular graph layout button (`Auto Layout`).
- **Step-by-Step String Processing Simulation:**
  - Turing-style horizontal tape visualizer showing consumed, active, and remaining characters.
  - Playback controls: `Run String` (immediate verdict), `Step ▶` (single symbol transition), `◀ Back` (step rewind), `⏮ Reset`, and `▶ Auto Play` with speed adjustment slider.
  - **Local Precomputed Stepping:** Computes simulation trace once, allowing instantaneous step forward/backward navigation with zero network latency.
  - **Fast-Path Verification:** $O(N)$ string verification via `accepts()` capable of evaluating $1,000,000+$ character inputs in under 50ms without trace allocation overhead.
  - Configurable trace truncation (`max_trace_steps`) returning `"trace_truncated": true` for large inputs.
  - Comprehensive execution trace table recording $(q_{\text{current}}, \sigma, q_{\text{next}})$ triples.
  - Clear, prominent `ACCEPTED` (green) or `REJECTED` (red) status badges with theoretical explanations.
  - Handles the empty string ($\varepsilon$), invalid alphabet symbols, and missing transitions without silent failure.
- **Import & Export Interoperability:**
  - **Export Graphviz DOT (`📊 Export DOT`):** Downloads complete Graphviz `.dot` syntax for generating publication-quality automata diagrams.
  - **Export JSON (`📤 Export JSON`):** Exports the active DFA configuration in standard JSON format.
  - **Import JSON (`📥 Import JSON`):** File picker to load and validate custom DFA definitions from local JSON files.
- **AI-Powered Natural Language DFA Creator with Automated Verification Loop:**
  - Natural language translation of formal language descriptions into valid DFAs via Groq's high-speed inference engine (`qwen/qwen3.8-27b`).
  - **Self-Correction Verification Loop:** The backend automatically generates positive and negative test cases, simulates them in the core Python engine, and triggers a self-correction feedback loop if discrepancies occur before rendering to the user.
  - **Algorithmic Minimality Check:** Checks whether AI-generated machines are minimal via Hopcroft's algorithm, reporting minimality metrics in the telemetry banner.
  - Interactive telemetry displays test pass counts and self-correction iterations.
  - In-memory thread-safe TTL cache (`cache.py`) to serve repeated prompt descriptions instantly.
  - Rate limiting via Flask-Limiter to protect API quotas.
  - One-click `Load into Simulator →` button to test and visually step through AI-synthesized machines.
- **AI Automata Auditor & Formal Verification Tool (`✦ AI Verify DFA`):**
  - Instant structural analysis: checks completeness ($\text{total}$ vs $\text{partial}$ transition function), detects unreachable states via BFS, and flags dead/sink states via linear reverse-graph BFS.
  - Generates mathematical language definitions $L(M)$, runs automated edge-case verification suites, and produces examiner viva questions with an audit score.
- **12 Comprehensive Demonstration & Benchmark Presets:**
  - *Classic Suffix & Substring:* Strings ending with `'01'`, Strings containing `'101'`, Strings ending with `'1'`, Strings starting and ending with `'1'`.
  - *Modulo & Parity:* Even number of `'0'`s, Binary number divisible by 3 (modulo 3), Binary number divisible by 4 (modulo 4), Even 0s AND Even 1s (4-state parity product).
  - *Advanced Patterns & Non-Binary:* Alternating 0s and 1s (no adjacent duplicates), No consecutive `'11'`s (Fibonacci language), Contains `'000'` as substring, Alphabet $\{a, b\}$: Starts with `'a'` and Ends with `'b'`.

---

## Technology stack and dependencies: versions

- **Backend Language & Framework:** Python 3.10+ (tested on Python 3.14.3), Flask 3.1.3, Gunicorn
- **Validation & Limits:** Pydantic 2.12.5, Flask-Limiter 4.1.1
- **Algorithms:** Pure Python Hopcroft DFA minimization, BFS equivalence, and Cartesian product constructions
- **Frontend Architecture:** Vanilla JavaScript (ES Modules: `engine.js`, `api.js`, `canvas.js`, `ui.js`, `ai.js`), HTML5 Canvas API (requestAnimationFrame + Zoom/Pan), CSS3
- **AI Integration:** Groq API (`qwen/qwen3.8-27b` fast reasoning model via `requests`) with automated verification & self-correction loop
- **Automated Testing Suite:** `pytest` 9.1.1 + Node.js cross-engine parity testing
- **Continuous Integration & Delivery:** GitHub Actions (Python 3.10, 3.11, 3.12 matrix) + Dockerfile (Gunicorn)

---

## Architecture Overview

The DFA Simulator is designed with a decoupled, scalable, and mathematically rigorous architecture:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Frontend (ES Modules & Canvas API)                   │
│  app.js ──► ui.js (DOM/tape) ──► canvas.js (rAF zoom/pan) ──► ai.js    │
│            └───────────────► api.js (fetch & offline fallback)         │
│                                  │                                     │
│                     ┌────────────┴────────────┐                        │
│                     ▼                         ▼                        │
│             [Client Offline]           [Flask REST API]                │
│            static/engine.js             app.py (Factory)               │
└───────────────────────────────────────────────┬────────────────────────┘
                                                │
                 ┌──────────────────────────────┼──────────────────────────────┐
                 ▼                              ▼                              ▼
          schemas.py                     algorithms.py                       dfa.py
    (Pydantic constraints)          (Pure formal algorithms)            (Core DFA Engine)
   - MAX_STATES (100)               - complete() (sink state)           - M = (Q, Σ, δ, q0, F)
   - MAX_ALPHABET (50)              - remove_unreachable()              - accepts() fast O(N)
   - MAX_INPUT_LENGTH (100k)        - minimize() (Hopcroft)             - simulate() trace
   - MAX_CONTENT_LENGTH (10MB)      - are_equivalent() (BFS witness)    - BFS graph analysis
                                    - complement/union/inter            - reverse-graph dead states
```

- **App Factory & Blueprints:** `create_app()` initializes Flask, registers blueprints (`api_bp`, `ai_bp`), configures `Flask-Limiter`, and hooks consistent JSON error handlers (400, 404, 413, 429, 500).
- **Core Automata Engine (`dfa.py`):** Immutable formal validation at instantiation, fast $O(N)$ string verification via `accepts()`, and linear graph analysis methods (`reachable_states`, `dead_states`, `missing_transitions`, `is_complete`).
- **Algorithms Layer (`algorithms.py`):** Pure functional mathematical transformations (Hopcroft's minimization, product BFS equivalence with shortest counterexample string, and boolean operations).
- **Client ES Modules (`static/*.js`):** Modular client engine, requestAnimationFrame rendering with zoom/pan, single-simulation precomputed trace stepping (no network calls on step/back/autoplay), and Groq AI telemetry.

---

## Configuration Reference (Environment Variables)

All application limits and integrations are configurable via environment variables or a `.env` file:

| Variable | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `PORT` | Integer | `5000` | Port for the web server to listen on. |
| `FLASK_DEBUG` | Boolean | `0` (False) | Enables Flask interactive debugger and auto-reloader. |
| `MAX_STATES` | Integer | `100` | Maximum allowable states in a DFA definition. |
| `MAX_ALPHABET` | Integer | `50` | Maximum allowable alphabet symbols in $\Sigma$. |
| `MAX_INPUT_LENGTH` | Integer | `100000` | Maximum input string length permitted for simulation. |
| `MAX_CONTENT_LENGTH` | Integer | `10485760` (10MB) | Maximum HTTP request body payload size (returns 413). |
| `RATELIMIT_ENABLED` | Boolean | `true` | Enables Flask-Limiter on AI endpoints (disable in tests). |
| `RATELIMIT_STORAGE_URI` | String | `memory://` | Storage backend for rate limiting counters. |
| `AI_RATE_LIMIT` | String | `20/minute` | Rate limit ceiling applied to `/api/ai-create` and `/api/ai-verify`. |
| `AI_CACHE_TTL` | Integer | `3600` | In-memory TTL cache duration (seconds) for AI DFA generation. |
| `GROQ_API_KEY` | String | `""` | API key for Groq Cloud LLM inference. |
| `GROQ_API_URL` | String | `https://api.groq.com/openai/v1/chat/completions` | Groq chat completion API endpoint. |
| `GROQ_MODEL` | String | `qwen/qwen3.8-27b` | Reasoning model identifier for AI creation & auditing. |

---

## REST API Reference

| Endpoint | Method | Request Body | Description |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | None | Serves the single-page application frontend. |
| `/health` | `GET` | None | Health status check, service name, and TTL cache telemetry. |
| `/api/presets` | `GET` | None | Returns the 12 canonical demonstration benchmark automata. |
| `/api/validate` | `POST` | `DFASchema` | Validates formal 5-tuple constraints ($Q, \Sigma, \delta, q_0, F$). |
| `/api/simulate` | `POST` | `{ dfa, input_string, include_trace, max_trace_steps }` | Simulates input string; supports fast-path evaluation and trace truncation. |
| `/api/minimize` | `POST` | `{ dfa }` | Minimizes DFA via Hopcroft's algorithm, returning canonical machine. |
| `/api/complete` | `POST` | `{ dfa }` | Adds a non-accepting sink state for all undefined transitions. |
| `/api/equivalent` | `POST` | `{ dfa1, dfa2 }` | Product BFS equivalence check returning boolean and witness counterexample. |
| `/api/ai-create` | `POST` | `{ description }` | Synthesizes DFA from English description with self-correction loop. |
| `/api/ai-verify` | `POST` | `{ dfa }` | Generates formal academic audit, edge test suite, and viva questions. |

---

## Installation: numbered setup commands

1. **Clone the repository:**
   ```bash
   git clone https://github.com/mansimersingh2704/dfa-simulator.git
   cd dfa-simulator
   ```

2. **Create and activate a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install required dependencies:**
   ```bash
   pip install -r requirements.txt
   # For testing and development tools:
   pip install -r requirements-dev.txt
   ```

4. **(Optional) Configure AI Creator API Key:**
   To use your own Groq API key, copy `.env.example` to `.env` or set the environment variable:
   ```bash
   set GROQ_API_KEY=your_groq_api_key_here
   ```

---

## How to run: exact command and entry point

1. **Development Server (Flask):**
   ```bash
   # Optional: set FLASK_DEBUG=1 for debug reload mode (default off)
   python app.py
   ```
2. **Production Server (Gunicorn):**
   ```bash
   gunicorn -w 4 -b 127.0.0.1:5000 app:app
   ```
3. **Containerized Deployment (Docker):**
   ```bash
   # Build Docker image
   docker build -t dfa-simulator .

   # Run container
   docker run -d -p 5000:5000 --env-file .env --name dfa-app dfa-simulator
   ```
4. **Access the application:**
   Open any modern browser and navigate to:
   ```text
   http://127.0.0.1:5000
   ```

---

## Example: sample automaton definition, input and output

### Sample DFA: Strings ending with '01'
- **States ($Q$):** `q0, q1, q2`
- **Alphabet ($\Sigma$):** `0, 1`
- **Start State ($q_0$):** `q0`
- **Accepting States ($F$):** `q2`
- **Transition Table ($\delta$):**
  - $\delta(q_0, 0) = q_1, \quad \delta(q_0, 1) = q_0$
  - $\delta(q_1, 0) = q_1, \quad \delta(q_1, 1) = q_2$
  - $\delta(q_2, 0) = q_1, \quad \delta(q_2, 1) = q_0$

### Execution Example 1 (Accepted String):
- **Input:** `1001`
- **Trace:**
  - Step 1: $q_0 \xrightarrow{1} q_0$
  - Step 2: $q_0 \xrightarrow{0} q_1$
  - Step 3: $q_1 \xrightarrow{0} q_1$
  - Step 4: $q_1 \xrightarrow{1} q_2$
- **Output:** **ACCEPTED** (Halts in state $q_2 \in F$).

### Execution Example 2 (Rejected String):
- **Input:** `1000`
- **Trace:** $q_0 \xrightarrow{1} q_0 \xrightarrow{0} q_1 \xrightarrow{0} q_1 \xrightarrow{0} q_1$
- **Output:** **REJECTED** (Halts in state $q_1 \notin F$).

---

## Project structure: modules and responsibilities

```text
dfa-simulator/
├── app.py                          # Flask app factory, blueprints & REST API controllers
├── dfa.py                          # Core formal DFA mathematical engine (M = (Q, Σ, δ, q0, F))
├── algorithms.py                   # Pure functional automata algorithms (minimize, complete, equivalent)
├── config.py                       # Configurable application limits & environment settings
├── schemas.py                      # Pydantic v2 validation models & request boundary guards
├── presets.py                      # 12 canonical benchmark automata definitions
├── cache.py                        # Thread-safe in-memory TTL response cache
├── requirements.txt                # Pinned production runtime dependencies
├── requirements-dev.txt            # Pinned development and testing dependencies
├── Dockerfile                      # Production Docker container definition (Python 3.11 + Gunicorn)
├── .dockerignore                   # Docker image build exclusion rules
├── .github/
│   └── workflows/
│       └── ci.yml                  # GitHub Actions CI matrix pipeline (Python 3.10-3.12 + Node 20)
├── README.md                       # Comprehensive project documentation
├── .gitignore                      # Git exclusion rules
├── .env.example                    # Sample environment variables for Groq AI
├── templates/
│   └── index.html                  # Single-page application interface with zoom/pan controls
├── static/
│   ├── style.css                   # Custom theme styling & dark mode support
│   ├── app.js                      # ES Module entry point
│   ├── engine.js                   # Client-side mirror DFA engine & DOT export
│   ├── api.js                      # Fetch API client layer with offline fallback
│   ├── canvas.js                   # Graph visualizer with requestAnimationFrame & zoom/pan
│   ├── ui.js                       # DOM binding & local simulation tape playback
│   └── ai.js                       # Groq AI DFA Creator & Auditor controller
├── tests/
│   ├── test_dfa.py                 # Core engine unit tests (validation & simulation)
│   ├── test_api.py                 # Core REST API endpoint verification tests
│   ├── test_scalability.py         # Configurable limits, fast-path, graph methods & cache tests
│   ├── test_algorithms.py          # Hopcroft minimization, equivalence & property tests
│   ├── test_ai_endpoints.py        # Mocked Groq AI creation, self-correction loop & audit tests
│   └── test_cross_verification.py  # Python vs JS cross-engine parity verification (Node.js)
├── TestCases/
│   ├── test_matrix.md              # Formal evaluation test matrix (T01 - T17)
│   └── sample_dfas.json            # Machine definitions & sample inputs
├── Report/
│   ├── CSET302_DFA_Simulator_Report.pdf # Formal Milestone-II technical report
│   └── DFA_Simulator_M1_Milestone1.pptx # Milestone-I design presentation slides
└── screenshots/                    # Captured live application feature screenshots
    ├── step_10_shot_1.png          # Full application overview
    ├── step_14_shot_1.png          # Formal definition & transition matrix
    ├── step_16_shot_1.png          # Visual graph canvas diagram
    ├── step_20_shot_1.png          # Step execution trace & acceptance verdict
    ├── step_24_shot_1.png          # AI DFA Creator interface
    ├── step_28_shot_1.png          # Divisible by 3 preset demonstration
    └── step_32_shot_1.png          # AI synthesized DFA result
```

---

## Testing: command, test data and expected behavior

### Running the Test Suite
Execute pytest across all test suites from the project root:
```bash
python -m pytest tests/ -v
```

### Test Suite Structure (47 Total Tests)
- **Engine Logic (`test_dfa.py`, 10 tests):**
  - Validation of non-empty $Q$ and $\Sigma$.
  - Start state membership $q_0 \in Q$ and subset check $F \subseteq Q$.
  - Detection and rejection of non-deterministic transitions.
  - Acceptance and rejection across binary strings.
  - Empty string ($\varepsilon$) handling for both accepting and non-accepting start states.
  - Rejection of invalid alphabet symbols.
  - Explicit handling and reporting of missing transitions in partial DFAs.
- **REST API Contracts (`test_api.py`, 6 tests):**
  - `GET /` serves HTML frontend.
  - `GET /api/presets` returns the 12 benchmark configurations.
  - `POST /api/validate` validates formal specifications.
  - `POST /api/simulate` processes string and returns step triples.
- **Scalability & Limits (`test_scalability.py`, 11 tests):**
  - Enforcement of `MAX_STATES`, `MAX_ALPHABET`, and `MAX_INPUT_LENGTH` boundaries.
  - Fast simulation path with `accepts()` for 1,000,000-character inputs in $< 0.05$s.
  - Linear reachability and dead-state detection graph methods.
  - Simulation trace suppression (`include_trace: false`) and truncation (`max_trace_steps`).
  - `/health` endpoint and in-memory TTL cache expiration.
- **Automata Algorithms (`test_algorithms.py`, 12 tests):**
  - Hopcroft's DFA minimization algorithm.
  - DFA completion with non-accepting sink state.
  - Product automaton BFS language equivalence with shortest witness counterexample.
  - Boolean closure operations: complement, union, intersection.
  - Property-based testing comparing original vs minimized on all strings up to length 8.
- **AI Integrations (`test_ai_endpoints.py`, 7 tests):**
  - Mocked Groq AI chat completion requests.
  - Self-correction feedback loop triggering on pre-flight test failure.
  - Robust handling of missing keys, non-JSON output, and malformed definitions.
  - AI academic audit verification and static fallback mode.
- **Cross-Engine Parity (`test_cross_verification.py`, 1 test / 15 assertions):**
  - Uses Node.js to simulate the same test cases on `static/engine.js` and asserts 100% trace and verdict equality with `dfa.py`.

### Continuous Integration (GitHub Actions)
The repository includes automated CI in `.github/workflows/ci.yml` running on Python 3.10, 3.11, and 3.12 runners with Node.js 20 installed for cross-engine parity testing. Runs automatically on every push and pull request to `main`.

---

## Known limitations and troubleshooting

- **Canvas Visual Density:** On complex automata ($> 7$ states) with numerous transitions, edge labels may cluster. Users can drag nodes to arrange them cleanly, zoom/pan the viewport, or click **Auto Layout**.
- **Alphabet Character Size:** Input alphabet symbols must be single characters (e.g., `'0'`, `'1'`, `'a'`). Multi-character tokens are not supported.
- **Incomplete DFAs:** Missing transitions are not silently completed into a sink state; the simulator explicitly halts with `REJECTED_MISSING_TRANSITION` to emphasize mathematical precision. A user can click **🔄 Complete** to explicitly make it total with a sink state.
- **Port In Use (5000):** If port 5000 is occupied, run with a custom port:
  ```bash
  set PORT=5050
  python app.py
  ```

---

## Team contributions and acknowledgements

### Group Members & Roles
- **Mansimer Singh:** Core DFA mathematical engine (`dfa.py`), pure automata algorithms module (`algorithms.py` — Hopcroft minimization, BFS equivalence, boolean product closure), and Groq AI synthesis module with automated self-correction loop.
- **Mayank Raj:** Flask web server architecture (`app.py`), App Factory and Blueprints pattern, Pydantic request boundary validation (`schemas.py`), in-memory TTL cache (`cache.py`), REST API endpoints, and test suite implementation (`tests/`).
- **Siddhi Sanap:** Frontend architecture and ES module refactoring (`static/canvas.js`, `static/ui.js`, `static/engine.js`, `static/api.js`, `static/ai.js`), interactive HTML5 Canvas visual graph editor with `requestAnimationFrame` and zoom/pan controls, responsive CSS styling, and project documentation.

### Acknowledgements
- Developed for **CSET302: Automata Theory and Computability**, Bennett University.
- Prescribed curriculum aligned with Hopcroft, Motwani, and Ullman's *Introduction to Automata Theory, Languages, and Computation*.
