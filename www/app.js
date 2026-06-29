// app.js -- two touch joysticks streaming control packets over a WebSocket.
//
// Packet format matches config.CHANNEL_ORDER on the Pico:
//   "throttle,rudder,aileron,elevator"
// throttle in [0,1]; rudder/aileron/elevator in [-1,1].

(() => {
  "use strict";

  // --- Joystick widget -----------------------------------------------------
  // axes: {x: 'spring'|'hold', y: 'spring'|'hold'}
  class Joystick {
    constructor(canvas, opts) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.holdX = opts.x === "hold";
      this.holdY = opts.y === "hold";
      this.x = opts.startX || 0;   // -1..1
      this.y = opts.startY || 0;   // -1..1 (up = +1)
      this.pointerId = null;
      this.draw();

      canvas.addEventListener("pointerdown", (e) => this._down(e));
      canvas.addEventListener("pointermove", (e) => this._move(e));
      canvas.addEventListener("pointerup",   (e) => this._up(e));
      canvas.addEventListener("pointercancel", (e) => this._up(e));
    }

    _pos(e) {
      const r = this.canvas.getBoundingClientRect();
      const cx = r.width / 2, cy = r.height / 2;
      let dx = (e.clientX - r.left - cx) / cx;
      let dy = (e.clientY - r.top - cy) / cy;
      // clamp into the unit circle
      const m = Math.hypot(dx, dy);
      if (m > 1) { dx /= m; dy /= m; }
      this.x = dx;
      this.y = -dy;        // screen y is inverted; up should be positive
      this.draw();
    }

    _down(e) {
      this.pointerId = e.pointerId;
      this.canvas.setPointerCapture(e.pointerId);
      this._pos(e);
      e.preventDefault();
    }
    _move(e) {
      if (e.pointerId !== this.pointerId) return;
      this._pos(e);
      e.preventDefault();
    }
    _up(e) {
      if (e.pointerId !== this.pointerId) return;
      this.pointerId = null;
      if (!this.holdX) this.x = 0;
      if (!this.holdY) this.y = 0;
      this.draw();
      e.preventDefault();
    }

    draw() {
      const c = this.ctx, w = this.canvas.width, h = this.canvas.height;
      const cx = w / 2, cy = h / 2, R = Math.min(w, h) / 2 - 14;
      c.clearRect(0, 0, w, h);
      // crosshair
      c.strokeStyle = "#30363d"; c.lineWidth = 1;
      c.beginPath(); c.moveTo(cx, cy - R); c.lineTo(cx, cy + R);
      c.moveTo(cx - R, cy); c.lineTo(cx + R, cy); c.stroke();
      // ring
      c.beginPath(); c.arc(cx, cy, R, 0, Math.PI * 2); c.stroke();
      // knob
      const kx = cx + this.x * R, ky = cy - this.y * R;
      c.fillStyle = "#58a6ff";
      c.beginPath(); c.arc(kx, ky, 26, 0, Math.PI * 2); c.fill();
    }
  }

  // --- Set up the two sticks ----------------------------------------------
  // Left: x = rudder (spring), y = throttle (hold). Start at bottom => throttle 0.
  const left  = new Joystick(document.getElementById("left"),  { x: "spring", y: "hold", startY: -1 });
  // Right: x = aileron (spring), y = elevator (spring)
  const right = new Joystick(document.getElementById("right"), { x: "spring", y: "spring" });

  const el = (id) => document.getElementById(id);
  // Width is reserved in CSS (.labels b), so the sign never reflows the layout.
  const fmt = (v) => v.toFixed(2);

  function channels() {
    const throttle = (left.y + 1) / 2;   // map [-1,1] -> [0,1]
    const rudder   = left.x;
    const aileron  = right.x;
    const elevator = right.y;
    return { throttle, rudder, aileron, elevator };
  }

  // --- WebSocket with auto-reconnect --------------------------------------
  let ws = null, connected = false;
  let rttAvg = null;                 // smoothed round-trip time (ms)
  const status = el("status");

  function setStatus(cls, text) {
    status.className = "status " + cls;
    status.textContent = text;
  }

  function connect() {
    ws = new WebSocket(`ws://${location.host}/ws`);
    ws.onopen = () => { connected = true; setStatus("connected", "connected"); };
    ws.onclose = () => {
      connected = false;
      setStatus("disconnected", "reconnecting…");
      setTimeout(connect, 600);
    };
    ws.onerror = () => { try { ws.close(); } catch (_) {} };
    ws.onmessage = (ev) => {
      try {
        const t = JSON.parse(ev.data);
        if (t.fs) setStatus("failsafe", "FAILSAFE");
        else if (connected) setStatus("connected", "connected");
        if (t.pong !== undefined) {
          const rtt = performance.now() - t.pong;
          rttAvg = (rttAvg === null) ? rtt : rttAvg * 0.8 + rtt * 0.2;
          el("rtt").textContent = Math.round(rttAvg);
        }
        if (t.imu) {
          el("imu").classList.remove("hidden");
          el("v-pitch").textContent = Math.round(t.imu.pitch);
          el("v-roll").textContent = Math.round(t.imu.roll);
        }
      } catch (_) {}
    };
  }

  // --- Stream loop ---------------------------------------------------------
  const STREAM_HZ = 100;                            // control packet rate
  const STREAM_MS = Math.max(1, Math.round(1000 / STREAM_HZ));
  let uiTick = 0;
  setInterval(() => {
    const ch = channels();
    // Send every tick (fast); refresh the on-screen numbers ~20 Hz (cheap).
    if (connected && ws && ws.readyState === WebSocket.OPEN) {
      // 5th field = browser timestamp, echoed back as "pong" for RTT.
      ws.send(`${ch.throttle.toFixed(3)},${ch.rudder.toFixed(3)},` +
              `${ch.aileron.toFixed(3)},${ch.elevator.toFixed(3)},` +
              `${Math.round(performance.now())}`);
    }
    if (uiTick++ % Math.ceil(STREAM_HZ / 20) === 0) {
      el("v-throttle").textContent = fmt(ch.throttle);
      el("v-rudder").textContent = fmt(ch.rudder);
      el("v-elevator").textContent = fmt(ch.elevator);
      el("v-aileron").textContent = fmt(ch.aileron);
    }
  }, STREAM_MS);

  // keep canvases crisp on resize / orientation change
  window.addEventListener("resize", () => { left.draw(); right.draw(); });

  connect();
})();
