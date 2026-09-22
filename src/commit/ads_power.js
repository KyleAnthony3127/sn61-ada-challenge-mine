/* Independent conformance families. All submitted inputs are owned by this function. */
async function detect_ads_power() {
  function candidateContract() {
    if (typeof RTCIceCandidate !== "function") return false;
    function read(literal, eventRequired = false) {
      const input = { candidate: literal, sdpMid: "contract", sdpMLineIndex: 1,
        usernameFragment: "supplied" };
      const candidate = new RTCIceCandidate(input);
      const json = candidate.toJSON();
      if (input.candidate !== literal || candidate.sdpMid !== input.sdpMid
        || candidate.sdpMLineIndex !== 1 || json.sdpMid !== input.sdpMid
        || json.sdpMLineIndex !== 1 || json.candidate !== candidate.candidate) return null;
      if (eventRequired) {
        if (typeof RTCPeerConnectionIceEvent !== "function") return null;
        const event = new RTCPeerConnectionIceEvent("icecandidate", { candidate });
        if (event.candidate !== candidate || event.isTrusted !== false) return null;
      } else if (candidate.usernameFragment !== "supplied"
        || json.usernameFragment !== "supplied") return null;
      return typeof candidate.candidate === "string" ? candidate.candidate : null;
    }
    const line = (address, category) => `candidate:11 1 udp 12345 ${address} 4567 typ ${category}`;
    function pattern(filter) {
      const hostname = line("sample.local", "host");
      if (read(hostname, filter) !== hostname || read("", filter) !== "") return false;
      const addresses = filter ? ["192.0.2.31", "2001:db8::31"] : ["192.0.2.31", "198.51.100.47"];
      for (const address of addresses) {
        for (const type of ["host", "srflx"]) {
          const input = line(address, type);
          const output = read(input, filter);
          if (output === null) return false;
          if (filter && type === "srflx") { if (output !== input) return false; }
          else if (output === input || (!filter && output.length === 0)) return false;
        }
      }
      return true;
    }
    return pattern(true) || pattern(false);
  }
  function configurationContract() {
    let peer;
    let matched = false;
    let closed = false;
    const urls = (configuration) => (configuration.iceServers || [])
      .flatMap((server) => [server.urls || []].flat());
    const supplied = ["turn:one.invalid:3478", "turn:two.invalid:3478"];
    const config = (endpoint) => ({ iceCandidatePoolSize: 0, iceTransportPolicy: "relay",
      iceServers: endpoint ? [{ urls: endpoint, username: "x", credential: "x" }] : [] });
    function replaced() {
      const result = peer.getConfiguration();
      const values = urls(result);
      return result.iceTransportPolicy === "relay" && result.iceCandidatePoolSize === 0
        && values.some((value) => typeof value === "string" && /^stuns?:/i.test(value))
        && !values.some((value) => supplied.includes(value));
    }
    try {
      peer = new RTCPeerConnection(config(supplied[0]));
      if (!replaced()) return false;
      peer.setConfiguration(config(null));
      if (urls(peer.getConfiguration()).length) return false;
      peer.setConfiguration(config(supplied[1]));
      matched = replaced();
    } finally {
      if (peer) { peer.close(); closed = peer.signalingState === "closed"; }
    }
    return matched && closed;
  }
  function graphicsContract() {
    function inspect(scope) {
      const canvas = scope.document.createElement("canvas");
      canvas.width = 1; canvas.height = 1;
      let gl;
      let loss;
      try {
        gl = canvas.getContext("webgl");
        if (!gl || gl.isContextLost()) return false;
        loss = gl.getExtension("WEBGL_lose_context");
        if (!loss) return false;
        for (let attempt = 0; attempt < 8 && gl.getError() !== gl.NO_ERROR; attempt += 1) {
          /* Drain the previous errors. */
        }
        const invalid = () => gl.getParameter(0xdead) === null && gl.getError() === gl.INVALID_ENUM;
        if (!invalid()) return false;
        // Test only null/non-null before the extension is enabled; no identity value is retained.
        for (const enumeration of [0x9245, 0x9246]) {
          if (gl.getParameter(enumeration) === null
            || gl.getError() !== gl.INVALID_ENUM) return false;
        }
        if (!gl.getExtension("WEBGL_debug_renderer_info")) return false;
        const owned = [0.125, 0.25, 0.5, 1];
        gl.clearColor(...owned);
        const state = gl.getParameter(gl.COLOR_CLEAR_VALUE);
        if (!state || state.length !== 4
          || !owned.every((value, index) => state[index] === value)) return false;
        loss.loseContext();
        if (!gl.isContextLost()) return false;
        if (gl.getParameter(0x9245) === null || gl.getParameter(0x9246) === null
          || gl.getParameter(gl.COLOR_CLEAR_VALUE) !== null
            || gl.getParameter(0xdead) !== null) return false;
        const error = gl.getError();
        return (error === gl.CONTEXT_LOST_WEBGL || error === gl.NO_ERROR)
          && gl.getError() === gl.NO_ERROR;
      } finally {
        try { if (gl && loss && !gl.isContextLost()) loss.loseContext(); } catch { /* Released. */ }
        canvas.width = 0; canvas.height = 0; canvas.remove();
      }
    }
    let frame;
    try {
      if (!inspect(window)) return false;
      frame = document.createElement("iframe"); frame.hidden = true; document.body.append(frame);
      return inspect(frame.contentWindow);
    } finally { frame?.remove(); }
  }
  function geometry(scope) {
    const doc = scope.document;
    if (!doc?.body) return false;
    const host = doc.createElement("div");
    host.style.cssText = "all:initial!important;position:fixed!important;left:0!important;"
      + "top:0!important;width:256px!important;height:256px!important;"
      + "border:0!important;padding:0!important;margin:0!important;zoom:1!important;"
      + "transform:none!important;visibility:hidden!important;";
    doc.body.append(host);
    const box = doc.createElement("div");
    box.style.cssText = "all:initial!important;position:absolute!important;display:block!important;"
      + "left:20px!important;top:40px!important;width:64.125px!important;height:32.25px!important;"
      + "border:0!important;padding:0!important;margin:0!important;zoom:1!important;"
      + "box-sizing:content-box!important;transform:none!important;";
    host.append(box);
    const fields = ["x", "y", "width", "height"];
    const serialized = [...fields, "left", "top", "right", "bottom"];
    try {
      for (const ancestor of [false, true]) {
        for (const transform of ["none", "translate(0px,0px)", "perspective(512px)",
          "translateZ(0px)", "scale3d(1,1,1)"]) {
          host.style.setProperty("transform", "none", "important");
          box.style.setProperty("transform", "none", "important");
          (ancestor ? host : box).style.setProperty("transform", transform, "important");
          const activated = transform === "translateZ(0px)" || transform === "scale3d(1,1,1)";
          const bounds = box.getBoundingClientRect();
          const list = box.getClientRects();
          const rect = list.item(0);
          const repeat = box.getClientRects().item(0);
          const range = doc.createRange();
          range.selectNode(box);
          const ranged = range.getBoundingClientRect();
          range.detach();
          if (list.length !== 1 || !rect || !repeat || rect !== list[0]
            || box.offsetWidth !== 64 || box.offsetHeight !== 32
            || bounds.width !== 64.125 || bounds.height !== 32.25) return false;
          if (!fields.every((key) => Number.isFinite(bounds[key]) && ranged[key] === bounds[key]
            && Number.isFinite(rect[key]) && repeat[key] === rect[key])) return false;
          if (rect.x !== bounds.x || rect.width !== bounds.width
            || (rect.y !== bounds.y) !== activated || (!activated
              && rect.height !== bounds.height)) return false;
          if (![bounds, rect, ranged].every((value) => {
            const json = value.toJSON();
            return serialized.every((key) => json[key] === value[key]);
          })) return false;
        }
      }
      return true;
    } finally { host.remove(); }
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
              const tail = samples.subarray(256).some((value) => value !== 0);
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
  for (const probe of [candidateContract, configurationContract, graphicsContract]) {
    try { if (probe()) return true; } catch { /* Independent family remains available. */ }
  }
  let frame;
  try {
    if (geometry(window)) {
      frame = document.createElement("iframe"); frame.hidden = true; document.body.append(frame);
      if (geometry(frame.contentWindow)) return true;
    }
  } catch { /* Independent phase test remains available. */ }
  finally { frame?.remove(); }
  return await phaseContract() === "k-only";
}
window.detect_ads_power = detect_ads_power;
