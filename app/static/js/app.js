// Shared helpers
function post(url, data) {
  return fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data || {})}).then(r => r.json());
}
function chart(id, type, labels, datasets, opts) {
  const el = document.getElementById(id); if (!el || typeof Chart === "undefined") return;
  return new Chart(el, {type, data: {labels, datasets}, options: Object.assign({responsive: true, maintainAspectRatio: false, plugins: {legend: {display: datasets.length > 1}}}, opts || {})});
}
function speak(text, lang) {
  if (!("speechSynthesis" in window)) return alert("Text-to-speech is not supported in this browser.");
  const u = new SpeechSynthesisUtterance(text); u.lang = lang || "en-IN"; speechSynthesis.cancel(); speechSynthesis.speak(u);
}
// time-on-page ping for lessons (every 30s while the tab is visible)
function trackLessonTime(id) {
  setInterval(() => { if (!document.hidden) post("/api/lesson/" + id + "/ping", {seconds: 30}); }, 30000);
}
