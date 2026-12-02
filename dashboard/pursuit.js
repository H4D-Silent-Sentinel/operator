/* Pursuit grid on the Live tab. State comes from the capture process through /api/pursuit. */
function pursuitBar(id, value, fromZero) {
  const shown = fromZero ? value : (value + 1) / 2;
  const el = document.getElementById(id);
  el.style.width = Math.max(0, Math.min(1, shown)) * 100 + "%";
  document.getElementById(id.replace("Bar", "")).textContent = Number(value).toFixed(2);
}

function drawPursuit(state) {
  const canvas = document.getElementById("pursuitGrid");
  const ctx = canvas.getContext("2d");
  const w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = "#2e3338";
  ctx.lineWidth = 1;
  for (let i = 1; i < 8; i++) {
    ctx.beginPath();
    ctx.moveTo(w * i / 8, 0); ctx.lineTo(w * i / 8, h); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, h * i / 8); ctx.lineTo(w, h * i / 8); ctx.stroke();
  }
  ctx.strokeStyle = "#6cc5b9";
  ctx.strokeRect(w / 2 - 18, h / 2 - 18, 36, 36);

  const visual = state && state.visual;
  const track = visual && visual.tracks && visual.tracks[0];
  const sticks = (visual && visual.pursuer && visual.pursuer.sticks) || {yaw: 0, pitch: 0, throttle: 0};
  const mode = visual && visual.pursuer && visual.pursuer.mode;
  const reason = visual && visual.pursuer && visual.pursuer.reason;
  const status = document.getElementById("pursuitStatus");
  if (!visual) status.textContent = "Sticks move only after a detected drone is confirmed.";
  else if (mode === "autonomous") status.textContent = "Confirmed drone. Sticks follow where it sits in the picture.";
  else if (reason === "unconfirmed") status.textContent = "Drone detected, not confirmed yet. Sticks held.";
  else status.textContent = "No confirmed drone. Sticks held.";
  const plots = state && state.radar && state.radar.tracks ? state.radar.tracks.length : 0;
  document.getElementById("pursuitRadar").textContent = state && state.radar
    ? "Radar connected. " + plots + " plot" + (plots === 1 ? "" : "s") + "."
    : "Radar: no plots yet. The radar socket stays open.";
  pursuitBar("pursuitYawBar", sticks.yaw || 0, false);
  pursuitBar("pursuitPitchBar", sticks.pitch || 0, false);
  pursuitBar("pursuitThrottleBar", sticks.throttle || 0, false);
  if (!track || !track.bbox) return;
  const box = track.bbox;
  const cx = (box[0] + box[2] / 2) * w;
  const cy = (box[1] + box[3] / 2) * h;
  ctx.strokeStyle = "#e6b04a";
  ctx.lineWidth = 2;
  ctx.strokeRect(box[0] * w, box[1] * h, box[2] * w, box[3] * h);
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(w / 2, h / 2);
  ctx.stroke();
  ctx.fillStyle = "#e6b04a";
  ctx.beginPath();
  ctx.arc(cx, cy, 5, 0, Math.PI * 2);
  ctx.fill();
}

function drawPursuitFromLive(stats) {
  const pursuit = stats && stats.pursuit;
  if (!pursuit) {
    drawPursuit(null);
    return;
  }
  drawPursuit({
    visual: {
      pursuer: {mode: pursuit.mode, reason: pursuit.reason, sticks: pursuit.sticks || {}},
      tracks: pursuit.bbox ? [{bbox: pursuit.bbox}] : [],
    },
  });
}
