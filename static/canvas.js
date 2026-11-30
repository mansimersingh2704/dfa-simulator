/**
 * Interactive HTML5 Canvas Graph Renderer (CSET302)
 * ===================================================
 * Optimized rendering loop using requestAnimationFrame with dirty flag.
 * Features:
 * - Zoom and Pan controls (wheel & canvas drag)
 * - Node drag-and-drop
 * - Curved two-way transitions & self-loop arcs
 * - Concentric double-circles for accepting states
 * - Amber glowing active-state and transition execution highlights
 */

const STATE_RADIUS = 26;

let canvas = null;
let ctx = null;
let dfaRef = { states: [], alphabet: [], transitions: {}, start_state: '', accepting_states: [] };
let nodeLayouts = {}; // state -> { x, y, radius }

let selectedState = null;
let activeState = null;
let activeEdge = null; // { from, to, symbol }

// Zoom & Pan transforms
let panX = 0;
let panY = 0;
let zoom = 1.0;
let isPanning = false;
let startPanX = 0;
let startPanY = 0;

// Node Dragging
let isDraggingNode = false;
let draggedNode = null;
let dragOffsetX = 0;
let dragOffsetY = 0;

// Dirty flag for requestAnimationFrame
let needsRedraw = true;
let animFrameId = null;

let onSelectionChangeCallback = null;

export function requestRedraw() {
  needsRedraw = true;
}

export function setSelectionChangeCallback(cb) {
  onSelectionChangeCallback = cb;
}

export function initCanvas(canvasElement) {
  canvas = canvasElement;
  ctx = canvas.getContext('2d');

  resizeCanvas();
  window.addEventListener('resize', resizeCanvas);

  setupCanvasEvents();
  startAnimationLoop();
}

function resizeCanvas() {
  if (!canvas || !ctx) return;
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = rect.width || 800;
  const h = 380;

  canvas.width = w * dpr;
  canvas.height = h * dpr;
  ctx.resetTransform();
  ctx.scale(dpr, dpr);
  requestRedraw();
}

function startAnimationLoop() {
  function loop() {
    if (needsRedraw) {
      draw();
      needsRedraw = false;
    }
    animFrameId = requestAnimationFrame(loop);
  }
  if (animFrameId) cancelAnimationFrame(animFrameId);
  animFrameId = requestAnimationFrame(loop);
}

export function screenToWorld(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const screenX = clientX - rect.left;
  const screenY = clientY - rect.top;
  return {
    x: (screenX - panX) / zoom,
    y: (screenY - panY) / zoom
  };
}

export function setDFA(dfa) {
  dfaRef = dfa;
  syncNodePositions();
  requestRedraw();
}

export function setActiveState(state, edge = null) {
  activeState = state;
  activeEdge = edge;
  requestRedraw();
}

export function getSelectedState() {
  return selectedState;
}

export function setSelectedState(state) {
  selectedState = state;
  if (onSelectionChangeCallback) onSelectionChangeCallback(state);
  requestRedraw();
}

export function resetZoomPan() {
  panX = 0;
  panY = 0;
  zoom = 1.0;
  updateZoomIndicator();
  requestRedraw();
}

export function zoomIn() {
  zoom = Math.min(zoom * 1.2, 4.0);
  updateZoomIndicator();
  requestRedraw();
}

export function zoomOut() {
  zoom = Math.max(zoom / 1.2, 0.3);
  updateZoomIndicator();
  requestRedraw();
}

function updateZoomIndicator() {
  const el = document.getElementById('zoom-percentage');
  if (el) {
    el.textContent = `${Math.round(zoom * 100)}%`;
  }
}

export function autoLayout() {
  if (!canvas) return;
  const states = dfaRef.states || [];
  const n = states.length;
  if (n === 0) return;

  const rect = canvas.getBoundingClientRect();
  const width = rect.width || 800;
  const height = 380;

  const centerX = width / 2;
  const centerY = height / 2;
  const radiusX = Math.min(width * 0.38, 260);
  const radiusY = Math.min(height * 0.35, 120);

  states.forEach((state, i) => {
    const angle = (2 * Math.PI * i) / n - Math.PI;
    const x = Math.round(centerX + radiusX * Math.cos(angle));
    const y = Math.round(centerY + radiusY * Math.sin(angle));
    nodeLayouts[state] = { x, y, radius: STATE_RADIUS };
  });

  resetZoomPan();
  requestRedraw();
}

function syncNodePositions() {
  const states = dfaRef.states || [];
  const existingStates = Object.keys(nodeLayouts);

  // Remove deleted states
  for (const s of existingStates) {
    if (!states.includes(s)) {
      delete nodeLayouts[s];
    }
  }

  // Add new states with clean positions
  states.forEach((s, idx) => {
    if (!nodeLayouts[s]) {
      const angle = (2 * Math.PI * idx) / Math.max(states.length, 1) - Math.PI;
      const x = Math.round(400 + 180 * Math.cos(angle));
      const y = Math.round(190 + 90 * Math.sin(angle));
      nodeLayouts[s] = { x, y, radius: STATE_RADIUS };
    }
  });
}

function getNodeAtCoords(worldX, worldY) {
  for (const [state, node] of Object.entries(nodeLayouts)) {
    if (Math.hypot(node.x - worldX, node.y - worldY) <= node.radius + 6) {
      return state;
    }
  }
  return null;
}

function setupCanvasEvents() {
  if (!canvas) return;

  canvas.addEventListener('mousedown', e => {
    const world = screenToWorld(e.clientX, e.clientY);
    const hit = getNodeAtCoords(world.x, world.y);

    if (hit) {
      setSelectedState(hit);
      draggedNode = hit;
      isDraggingNode = true;
      dragOffsetX = world.x - nodeLayouts[hit].x;
      dragOffsetY = world.y - nodeLayouts[hit].y;
    } else {
      setSelectedState(null);
      isPanning = true;
      startPanX = e.clientX - panX;
      startPanY = e.clientY - panY;
    }
  });

  window.addEventListener('mousemove', e => {
    if (isDraggingNode && draggedNode && nodeLayouts[draggedNode]) {
      const world = screenToWorld(e.clientX, e.clientY);
      nodeLayouts[draggedNode].x = Math.round(world.x - dragOffsetX);
      nodeLayouts[draggedNode].y = Math.round(world.y - dragOffsetY);
      requestRedraw();
    } else if (isPanning) {
      panX = e.clientX - startPanX;
      panY = e.clientY - startPanY;
      requestRedraw();
    }
  });

  window.addEventListener('mouseup', () => {
    isDraggingNode = false;
    draggedNode = null;
    isPanning = false;
  });

  // Wheel Zoom centered around cursor
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;

    const zoomFactor = e.deltaY < 0 ? 1.12 : 0.89;
    const newZoom = Math.max(0.25, Math.min(zoom * zoomFactor, 4.0));

    // Keep world position under mouse fixed
    panX = mouseX - (mouseX - panX) * (newZoom / zoom);
    panY = mouseY - (mouseY - panY) * (newZoom / zoom);
    zoom = newZoom;
    updateZoomIndicator();

    requestRedraw();
  }, { passive: false });
}

function drawBackgroundGrid(screenWidth, screenHeight, isDark) {
  const minX = -panX / zoom;
  const minY = -panY / zoom;
  const maxX = (screenWidth - panX) / zoom;
  const maxY = (screenHeight - panY) / zoom;

  const gridSize = 24;
  const startX = Math.floor(minX / gridSize) * gridSize;
  const startY = Math.floor(minY / gridSize) * gridSize;

  ctx.save();
  ctx.fillStyle = isDark ? 'rgba(255, 255, 255, 0.08)' : 'rgba(15, 23, 42, 0.08)';
  for (let x = startX; x <= maxX; x += gridSize) {
    for (let y = startY; y <= maxY; y += gridSize) {
      ctx.beginPath();
      ctx.arc(x, y, 1.2, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
  ctx.restore();
}

function draw() {
  if (!canvas || !ctx) return;
  const rect = canvas.getBoundingClientRect();
  const width = rect.width || 800;
  const height = 380;
  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';

  ctx.clearRect(0, 0, width, height);

  ctx.save();
  ctx.translate(panX, panY);
  ctx.scale(zoom, zoom);

  // Subtle grid dots in background
  drawBackgroundGrid(width, height, isDark);

  // Group transitions to detect bidirectional edges and concatenate symbols
  const edgeMap = new Map();
  for (const [from, transMap] of Object.entries(dfaRef.transitions || {})) {
    for (const [sym, to] of Object.entries(transMap)) {
      const key = `${from}->${to}`;
      if (!edgeMap.has(key)) {
        edgeMap.set(key, { from, to, symbols: [] });
      }
      edgeMap.get(key).symbols.push(sym);
    }
  }

  // Draw Edges
  edgeMap.forEach(edge => {
    drawEdge(edge, edgeMap, isDark);
  });

  // Draw States
  (dfaRef.states || []).forEach(state => {
    drawNode(state, isDark);
  });

  ctx.restore();
}

function drawEdge(edge, allEdges, isDark) {
  const fromNode = nodeLayouts[edge.from];
  const toNode = nodeLayouts[edge.to];
  if (!fromNode || !toNode) return;

  const label = edge.symbols.sort().join(', ');
  const isSelfLoop = (edge.from === edge.to);
  const hasReverse = allEdges.has(`${edge.to}->${edge.from}`);

  const isActive = activeEdge &&
    activeEdge.from === edge.from &&
    activeEdge.to === edge.to &&
    edge.symbols.includes(activeEdge.symbol);

  ctx.save();
  ctx.strokeStyle = isActive ? '#f59e0b' : (isDark ? '#94a3b8' : '#475569');
  ctx.fillStyle = isActive ? '#f59e0b' : (isDark ? '#fbbf24' : '#1e1b4b');
  ctx.lineWidth = isActive ? 3 : 2;

  if (isActive) {
    ctx.shadowColor = '#f59e0b';
    ctx.shadowBlur = 12;
  }

  if (isSelfLoop) {
    const loopRadius = 22;
    const loopCenterX = fromNode.x;
    const loopCenterY = fromNode.y - fromNode.radius - loopRadius + 6;

    ctx.beginPath();
    ctx.arc(loopCenterX, loopCenterY, loopRadius, 0.25 * Math.PI, 0.75 * Math.PI, true);
    ctx.stroke();

    const arrowX = fromNode.x + fromNode.radius * Math.sin(0.3);
    const arrowY = fromNode.y - fromNode.radius * Math.cos(0.3);
    drawArrowhead(arrowX - 2, arrowY - 10, arrowX, arrowY, 10);

    ctx.font = '600 12px "Fira Code", monospace';
    ctx.textAlign = 'center';
    ctx.fillText(label, loopCenterX, loopCenterY - loopRadius - 3);
  } else {
    const dx = toNode.x - fromNode.x;
    const dy = toNode.y - fromNode.y;
    const dist = Math.hypot(dx, dy);
    if (dist === 0) { ctx.restore(); return; }

    const ux = dx / dist;
    const uy = dy / dist;

    if (hasReverse) {
      const curvature = 26;
      const midX = (fromNode.x + toNode.x) / 2 - uy * curvature;
      const midY = (fromNode.y + toNode.y) / 2 + ux * curvature;

      const startX = fromNode.x + ux * fromNode.radius;
      const startY = fromNode.y + uy * fromNode.radius;
      const endX = toNode.x - ux * toNode.radius;
      const endY = toNode.y - uy * toNode.radius;

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.quadraticCurveTo(midX, midY, endX, endY);
      ctx.stroke();

      drawArrowhead(midX, midY, endX, endY, 10);

      const labelX = 0.25 * startX + 0.5 * midX + 0.25 * endX - uy * 10;
      const labelY = 0.25 * startY + 0.5 * midY + 0.25 * endY + ux * 10;

      ctx.font = '600 12px "Fira Code", monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      drawLabelBadge(label, labelX, labelY, isDark);
    } else {
      const startX = fromNode.x + ux * fromNode.radius;
      const startY = fromNode.y + uy * fromNode.radius;
      const endX = toNode.x - ux * toNode.radius;
      const endY = toNode.y - uy * toNode.radius;

      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.lineTo(endX, endY);
      ctx.stroke();

      drawArrowhead(startX, startY, endX, endY, 10);

      const labelX = (startX + endX) / 2 - uy * 12;
      const labelY = (startY + endY) / 2 + ux * 12;

      ctx.font = '600 12px "Fira Code", monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      drawLabelBadge(label, labelX, labelY, isDark);
    }
  }
  ctx.restore();
}

function drawLabelBadge(text, x, y, isDark) {
  const pad = 3;
  const metrics = ctx.measureText(text);
  const w = metrics.width + pad * 2;
  const h = 14 + pad * 2;

  ctx.save();
  ctx.fillStyle = isDark ? '#15172e' : '#ffffff';
  ctx.fillRect(x - w / 2, y - h / 2, w, h);
  ctx.fillStyle = isDark ? '#fbbf24' : '#1e1b4b';
  ctx.fillText(text, x, y);
  ctx.restore();
}

function drawArrowhead(fromX, fromY, toX, toY, size) {
  const angle = Math.atan2(toY - fromY, toX - fromX);
  ctx.beginPath();
  ctx.moveTo(toX, toY);
  ctx.lineTo(toX - size * Math.cos(angle - Math.PI / 6), toY - size * Math.sin(angle - Math.PI / 6));
  ctx.lineTo(toX - size * Math.cos(angle + Math.PI / 6), toY - size * Math.sin(angle + Math.PI / 6));
  ctx.closePath();
  ctx.fill();
}

function drawNode(state, isDark) {
  const node = nodeLayouts[state];
  if (!node) return;

  const isStart = (state === dfaRef.start_state);
  const isAccepting = (dfaRef.accepting_states || []).includes(state);
  const isSelected = (state === selectedState);
  const isActive = (state === activeState);

  ctx.save();

  if (isActive) {
    ctx.shadowColor = '#f59e0b';
    ctx.shadowBlur = 18;
  }

  // Circle fill
  ctx.beginPath();
  ctx.arc(node.x, node.y, node.radius, 0, 2 * Math.PI);
  if (isActive) {
    ctx.fillStyle = isDark ? '#3d2c10' : '#fef3c7';
  } else if (isSelected) {
    ctx.fillStyle = isDark ? '#26294d' : '#f1f5f9';
  } else {
    ctx.fillStyle = isDark ? '#1a1b35' : '#ffffff';
  }
  ctx.fill();

  // Circle border
  ctx.lineWidth = isSelected ? 3 : 2;
  if (isActive) {
    ctx.strokeStyle = '#f59e0b';
  } else if (isSelected) {
    ctx.strokeStyle = '#6366f1';
  } else {
    ctx.strokeStyle = isDark ? '#fbbf24' : '#1a1b35';
  }
  ctx.stroke();

  // Double circle for accepting states
  if (isAccepting) {
    ctx.beginPath();
    ctx.arc(node.x, node.y, node.radius - 5, 0, 2 * Math.PI);
    ctx.stroke();
  }

  // Start state incoming arrow
  if (isStart) {
    const arrowLen = 30;
    const startX = node.x - node.radius - arrowLen;
    const startY = node.y;
    const endX = node.x - node.radius;
    const endY = node.y;

    ctx.save();
    ctx.strokeStyle = '#d97706';
    ctx.fillStyle = '#d97706';
    ctx.lineWidth = 3;

    ctx.beginPath();
    ctx.moveTo(startX, startY);
    ctx.lineTo(endX, endY);
    ctx.stroke();
    drawArrowhead(startX, startY, endX, endY, 10);

    ctx.font = '700 11px sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText('Start', startX - 4, startY + 4);
    ctx.restore();
  }

  // State label
  ctx.font = '600 13px "Fira Code", monospace';
  ctx.fillStyle = isActive ? '#d97706' : (isDark ? '#f8fafc' : '#0f172a');
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(state, node.x, node.y);

  ctx.restore();
}
