/* Vozual Player: renderiza um documento .vzl sobre um <video>/<audio>.
 * As regras de mapeamento espelham vozual/mapping.py; mude os dois juntos. */
(() => {
  "use strict";

  const EMOTION_COLORS = {
    neutral: "#FFFFFF", shouting: "#FF5A3C", whispering: "#A9C4FF", trembling: "#C9A6FF",
    angry: "#FF4D4D", happy: "#FFD54A", sad: "#7FA7FF", fearful: "#B388FF", surprised: "#FFA940", disgusted: "#8BC34A",
  };
  const EMOTION_PT = {
    shouting: "gritando", whispering: "sussurrando", trembling: "voz trêmula", angry: "com raiva", happy: "alegre",
    sad: "triste", fearful: "com medo", surprised: "surpreso", disgusted: "com nojo",
  };

  // ---- mapeamento prosódia -> visual (igual a mapping.visual_for) ----
  function visualFor(word, emotion, intensity) {
    const loud = word.loudness * intensity;
    const scale = loud >= 0 ? 1 + 0.7 * Math.min(loud, 1.5) : 1 + 0.4 * Math.max(loud, -1);
    let weight = Math.round(400 + 300 * Math.max(Math.min(loud, 1), 0) - 100 * Math.max(-loud, 0));
    weight = Math.max(300, Math.min(900, weight));
    const tremorPx = 5 * Math.min(word.tremor * intensity, 1);
    const letterSpacingEm = 0.12 * Math.max(-word.rate, 0) * intensity;
    const color = EMOTION_COLORS[emotion] || "#FFFFFF";
    return { scale, weight, tremorPx, letterSpacingEm, color };
  }

  // ---- estado ----
  const $ = (id) => document.getElementById(id);
  const media = $("media"), captions = $("captions"), eventsBox = $("events"), status = $("status");
  const opts = {
    intensity: $("intensity"), size: $("optSize"), tremor: $("optTremor"), color: $("optColor"),
    spacing: $("optSpacing"), events: $("optEvents"), speaker: $("optSpeaker"), plain: $("optPlain"),
  };
  let doc = null;
  let cueIndex = 0;
  let renderedCueId = null, renderedKey = "";

  function setStatus(msg) { status.textContent = msg; }

  function loadDoc(json) {
    doc = json;
    doc.cues = (doc.cues || []).slice().sort((a, b) => a.start - b.start);
    doc.events = (doc.events || []).slice().sort((a, b) => a.start - b.start);
    cueIndex = 0; renderedCueId = null; renderedKey = "";
    captions.innerHTML = ""; eventsBox.innerHTML = "";
    const nWords = doc.cues.reduce((n, c) => n + (c.words || []).length, 0);
    setStatus(`${doc.cues.length} blocos, ${nWords} palavras, ${doc.events.length} sons. ` +
      `Gerado por ${doc.generator?.name || "?"} ${doc.generator?.version || ""} (${doc.generator?.transcription || ""}).`);
  }

  // ---- busca do cue ativo (os cues estão ordenados) ----
  function activeCue(t) {
    if (!doc) return null;
    const cues = doc.cues;
    if (cueIndex >= cues.length || t < cues[cueIndex].start - 1) cueIndex = 0;
    while (cueIndex < cues.length && cues[cueIndex].end < t) cueIndex++;
    let i = cueIndex;
    while (i > 0 && cues[i - 1].end >= t) i--;
    for (; i < cues.length && cues[i].start <= t; i++) if (cues[i].end >= t) return cues[i];
    return null;
  }

  // ---- renderização ----
  function renderCue(cue) {
    const intensity = parseFloat(opts.intensity.value);
    const plain = opts.plain.checked;
    const key = cue ? `${cue.id}|${intensity}|${plain}|${opts.size.checked}${opts.tremor.checked}${opts.color.checked}${opts.spacing.checked}${opts.speaker.checked}` : "";
    if (key === renderedKey) return;
    renderedKey = key;
    captions.innerHTML = "";
    if (!cue) return;

    const box = document.createElement("div");
    box.className = `vz-cue vz-emotion-${plain ? "neutral" : cue.emotion || "neutral"}`;
    if (opts.speaker.checked && cue.speaker) {
      const sp = document.createElement("span");
      sp.className = "vz-speaker";
      sp.textContent = cue.speaker + (!plain && cue.emotion && cue.emotion !== "neutral" ? ` · ${EMOTION_PT[cue.emotion] || cue.emotion}` : "");
      box.appendChild(sp);
    } else if (!plain && cue.emotion && cue.emotion !== "neutral" && !opts.color.checked) {
      const sp = document.createElement("span");
      sp.className = "vz-speaker";
      sp.textContent = EMOTION_PT[cue.emotion] || cue.emotion;
      box.appendChild(sp);
    }

    (cue.words || []).forEach((w, i) => {
      const span = document.createElement("span");
      span.className = "vz-word";
      span.textContent = (i ? " " : "") + w.text;
      if (!plain) {
        const v = visualFor(w, cue.emotion, intensity);
        if (opts.size.checked) { span.style.setProperty("--s", v.scale.toFixed(3)); span.style.setProperty("--w", v.weight); }
        if (opts.color.checked) span.style.setProperty("--c", v.color);
        if (opts.spacing.checked) span.style.setProperty("--ls", v.letterSpacingEm.toFixed(3) + "em");
        if (opts.tremor.checked && v.tremorPx >= 1.2) {
          span.classList.add("vz-tremble");
          if (v.tremorPx >= 3.5) span.classList.add("vz-tremble-hi");
          span.style.setProperty("--amp", v.tremorPx.toFixed(2) + "px");
        }
      }
      box.appendChild(span);
    });
    captions.appendChild(box);
  }

  function renderEvents(t) {
    if (!doc) return;
    const show = opts.events.checked && !opts.plain.checked;
    const active = show ? doc.events.filter((e) => e.start <= t && e.end >= t) : [];
    const key = active.map((e) => `${e.start}:${e.label}`).join("|");
    if (eventsBox.dataset.key === key) return;
    eventsBox.dataset.key = key;
    eventsBox.innerHTML = "";
    for (const e of active) {
      const chip = document.createElement("div");
      chip.className = "vz-event";
      chip.style.setProperty("--i", (0.85 + 0.5 * (e.intensity ?? 0.5)).toFixed(2));
      chip.textContent = `🔊 ${e.description}`;
      eventsBox.appendChild(chip);
    }
  }

  function tick() {
    if (doc) {
      const t = media.currentTime;
      renderCue(activeCue(t));
      renderEvents(t);
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);

  // ---- entrada: arquivos locais ou ?media=...&vzl=... ----
  $("mediaFile").addEventListener("change", (ev) => {
    const f = ev.target.files[0];
    if (f) media.src = URL.createObjectURL(f);
  });
  $("vzlFile").addEventListener("change", async (ev) => {
    const f = ev.target.files[0];
    if (!f) return;
    try { loadDoc(JSON.parse(await f.text())); } catch (e) { setStatus("Arquivo .vzl inválido: " + e.message); }
  });
  opts.intensity.addEventListener("input", () => { $("intensityOut").value = parseFloat(opts.intensity.value).toFixed(2); renderedKey = ""; });
  for (const k of ["size", "tremor", "color", "spacing", "events", "speaker", "plain"]) opts[k].addEventListener("change", () => { renderedKey = ""; eventsBox.dataset.key = ""; });

  const params = new URLSearchParams(location.search);
  if (params.get("media")) media.src = params.get("media");
  if (params.get("vzl")) {
    fetch(params.get("vzl")).then((r) => r.json()).then(loadDoc).catch((e) => setStatus("Não consegui carregar o .vzl: " + e.message));
  }

  // Atalhos: espaço = play/pause, setas = ±5 s, P = modo plano.
  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT") return;
    if (e.code === "Space") { e.preventDefault(); media.paused ? media.play() : media.pause(); }
    if (e.code === "ArrowRight") media.currentTime += 5;
    if (e.code === "ArrowLeft") media.currentTime -= 5;
    if (e.key === "p" || e.key === "P") { opts.plain.checked = !opts.plain.checked; renderedKey = ""; }
  });
})();
