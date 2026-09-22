/* Explicit timezone options must agree across Intl's reporting and formatting APIs. */
async function detect_gologin() {
  function timeZoneContract() {
    try {
      const instant = new Date(Date.UTC(2024, 0, 15, 12));
      const zones = ["Asia/Tokyo", "America/New_York", "Pacific/Honolulu"];
      const hours = [21, 7, 2];
      const reported = [];
      let violations = 0;
      for (let index = 0; index < zones.length; index += 1) {
        const formatter = new Intl.DateTimeFormat("en-GB", {
          timeZone: zones[index], hour: "2-digit", hourCycle: "h23",
        });
        const hour = formatter.formatToParts(instant).find((item) => item.type === "hour");
        if (!hour || Number(hour.value) !== hours[index]) return false;
        const options = formatter.resolvedOptions();
        if (typeof options.timeZone !== "string" || options.hourCycle !== "h23") return false;
        reported.push(options.timeZone);
        if (options.timeZone !== zones[index]) violations += 1;
      }
      // Collapsing explicit, different zones while formatting them correctly is contradictory.
      return violations >= 2 && new Set(reported).size === 1;
    } catch {
      return false;
    }
  }
  async function phaseContract() {
    async function inspect(scope) {
      if (typeof scope.OfflineAudioContext !== "function") return null;
      const active = [];
      for (const rate of [8192, 32768]) {
        for (const automation of ["a-rate", "k-rate"]) {
          let altered;
          for (const treatment of ["reverse", "mute", "zero"]) {
            let source;
            let gain;
            try {
              const context = new scope.OfflineAudioContext(1, 384, rate);
              source = context.createOscillator();
              gain = context.createGain();
              source.type = "sine";
              source.detune.value = 0;
              source.frequency.automationRate = automation;
              const frequency = treatment === "zero" ? 0 : 0.5;
              source.frequency.setValueAtTime(frequency, 0);
              source.frequency.setValueAtTime(-frequency, 128 / rate);
              source.frequency.setValueAtTime(0, 256 / rate);
              gain.gain.value = treatment === "mute" ? 0 : 1;
              source.connect(gain);
              gain.connect(context.destination);
              if (source.frequency.automationRate !== automation || source.type !== "sine"
                || source.detune.value !== 0) return null;
              source.start();
              const buffer = await context.startRendering();
              if (context.state !== "closed" || buffer.length !== 384
                || buffer.sampleRate !== rate || buffer.numberOfChannels !== 1) return null;
              const samples = buffer.getChannelData(0);
              if (!samples.every(Number.isFinite)) return null;
              const prefix = samples.subarray(0, 256).some((value) => value !== 0);
              // Float32 cancellation is approximate: normal engines retain tiny residuals.
              // Compare with this experiment's signal, not a browser-specific sample hash.
              const peak = samples.subarray(0, 256).reduce(
                (maximum, value) => Math.max(maximum, Math.abs(value)), 0,
              );
              const tolerance = Math.max(1e-7, peak * 1e-5);
              const tail = samples.subarray(256).some((value) => Math.abs(value) > tolerance);
              if (prefix !== (treatment === "reverse")) return null;
              if (treatment === "reverse") altered = tail;
              else if (tail) return null;
            } finally {
              try { source?.disconnect(); } catch { /* Isolated resource. */ }
              try { gain?.disconnect(); } catch { /* Isolated resource. */ }
            }
          }
          active.push(altered);
        }
      }
      if (active[0] !== active[2] || active[1] !== active[3]) return null;
      return active[0] && active[1] ? "both" : !active[0] && active[1] ? "k-only" : null;
    }
    let frame;
    try {
      const first = await inspect(window);
      if (!first) return null;
      frame = document.createElement("iframe");
      frame.hidden = true;
      document.body.append(frame);
      return await inspect(frame.contentWindow) === first ? first : null;
    } catch { return null; }
    finally { frame?.remove(); }
  }
  async function completionEvidence() {
    if (typeof RTCPeerConnection !== "function") return false;
    const observed = () => new Promise((resolve) => {
      let peer;
      let timer;
      let complete = false;
      let count = 0;
      const finish = () => {
        if (complete) return;
        complete = true; clearTimeout(timer);
        const matched = peer?.iceGatheringState === "complete" && count === 2;
        try { peer?.close(); } catch { /* No remote peer. */ }
        resolve(matched);
      };
      try {
        peer = new RTCPeerConnection();
        peer.createDataChannel("local-state");
        peer.onicecandidate = (event) => { if (event.candidate) count += 1; else finish(); };
        peer.onicegatheringstatechange = () => {
          if (peer.iceGatheringState === "complete") finish();
        };
        timer = setTimeout(finish, 1600);
        peer.createOffer().then((offer) => {
          if (!complete) return peer.setLocalDescription(offer);
          return undefined;
        }).catch(() => { count = -1; finish(); });
      } catch { count = -1; finish(); }
    });
    let positives = 0;
    for (let attempt = 0; attempt < 4; attempt += 1) {
      if (await observed()) positives += 1;
      if (positives >= 3) return true;
      if (positives + 3 - attempt < 3) return false;
    }
    return false;
  }
  if (timeZoneContract()) return true;
  const phase = await phaseContract();
  if (phase !== null) return phase === "both";
  // ICE cardinality alone is not product evidence. Require an independent Intl
  // override contradiction as corroboration when the full formatting contract fails.
  let contradictory = false;
  try {
    const first = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Tokyo",
    }).resolvedOptions();
    const second = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Pacific/Honolulu",
    }).resolvedOptions();
    contradictory = typeof first.timeZone === "string" && first.timeZone === second.timeZone;
  } catch { return false; }
  return contradictory && await completionEvidence();
}
window.detect_gologin = detect_gologin;
