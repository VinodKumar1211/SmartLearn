// Client-side exam proctoring: webcam face detection (TF.js BlazeFace), phone detection (COCO-SSD),
// tab/blur/copy/paste monitoring and microphone loudness. Only counters leave the browser - no video is stored.
window.Proctor = (function () {
  const S = {faces: 0, frames: 0, noFace: 0, multi: 0, away: 0, turns: 0, lastAway: false, phone: 0, blurSecs: 0, answerChanges: 0,
             noise: 0, noiseN: 0, qTimes: [], lastQ: Date.now()};
  let cfg, face, objm, hiddenAt = null, audioAn = null;
  const send = (kind, detail) => post("/api/proctor/event", {session: cfg.session, quiz_id: cfg.quizId, kind, detail: detail || ""}).catch(() => {});

  async function init(c) {
    cfg = c;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({video: {width: 320, height: 240}, audio: true});
      cfg.video.srcObject = stream; cfg.video.classList.remove("d-none");
      try {
        const ac = new (window.AudioContext || window.webkitAudioContext)(); const src = ac.createMediaStreamSource(stream);
        audioAn = ac.createAnalyser(); audioAn.fftSize = 512; src.connect(audioAn);
      } catch (e) {}
      if (window.blazeface) face = await blazeface.load();
      if (window.cocoSsd) { try { objm = await cocoSsd.load({base: "lite_mobilenet_v2"}); } catch (e) {} }
      setInterval(tick, 1000);
      if (objm) setInterval(phoneCheck, 5000);
    } catch (e) {
      send("camera_denied", String(e.name || e));
      alert("Camera/microphone access was not granted. The test will continue, but this will be reported to your teacher.");
    }
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) { hiddenAt = Date.now(); send("tab_hidden"); }
      else if (hiddenAt) { const s = ((Date.now() - hiddenAt) / 1000).toFixed(1); S.blurSecs += +s; send("tab_return", s + "s away"); hiddenAt = null; }
    });
    window.addEventListener("blur", () => { if (!document.hidden) send("window_blur"); });
    ["copy", "paste", "cut"].forEach(k => document.addEventListener(k, e => { e.preventDefault(); send(k); }));
    document.addEventListener("contextmenu", e => e.preventDefault());
    document.addEventListener("change", e => {
      if (e.target.type === "radio") {
        const card = e.target.closest(".question"); if (card.dataset.done) S.answerChanges++; card.dataset.done = 1;
        S.qTimes.push((Date.now() - S.lastQ) / 1000); S.lastQ = Date.now();
      }
    });
  }

  async function tick() {
    S.frames++;
    if (audioAn) { const d = new Uint8Array(audioAn.fftSize); audioAn.getByteTimeDomainData(d);
      let s = 0; for (const v of d) s += ((v - 128) / 128) ** 2; S.noise += Math.sqrt(s / d.length) * 4; S.noiseN++; }
    if (!face || cfg.video.readyState < 2) return;
    const preds = await face.estimateFaces(cfg.video, false);
    S.faces += preds.length;
    if (preds.length === 0) { S.noFace++; if (S.noFace % 5 === 1) send("no_face"); S.lastAway = true; return; }
    if (preds.length > 1) { S.multi++; if (S.multi % 5 === 1) send("multiple_faces", preds.length + " faces"); }
    // head-pose proxy: nose offset from eye midpoint relative to eye distance
    const [re, le, nose] = preds[0].landmarks; const mid = (re[0] + le[0]) / 2, dist = Math.abs(re[0] - le[0]) || 1;
    const away = Math.abs(nose[0] - mid) / dist > 0.35;
    if (away) { S.away++; if (!S.lastAway) { S.turns++; send("head_turn"); } }
    S.lastAway = away;
  }
  async function phoneCheck() {
    if (!objm || cfg.video.readyState < 2) return;
    const r = await objm.detect(cfg.video);
    if (r.some(o => o.class === "cell phone" && o.score > 0.5)) { S.phone++; send("phone_detected"); }
  }
  function summary(seconds) {
    const f = Math.max(S.frames, 1), qt = S.qTimes;
    const mean = qt.reduce((a, b) => a + b, 0) / (qt.length || 1);
    const sd = Math.sqrt(qt.reduce((a, b) => a + (b - mean) ** 2, 0) / (qt.length || 1));
    return {seconds, avg_face_count: S.faces / f, no_face_ratio: S.noFace / f, multiple_faces_ratio: S.multi / f, gaze_away_ratio: S.away / f,
            head_turn_count: S.turns, phone_detected: S.phone, blur_seconds: S.blurSecs, answer_changes: S.answerChanges,
            audio_noise_level: S.noiseN ? Math.min(1, S.noise / S.noiseN) : 0, time_variance: mean ? Math.min(1.5, sd / mean) : 0};
  }
  return {init, summary};
})();
