/* Reversible, authored geometry and bounded completion-state observations. */
async function detect_dolphin_anty() {
  function inspect(scope) {
    const doc = scope.document;
    if (!doc?.body) return false;
    const host = doc.createElement("div");
    const box = doc.createElement("div");
    const style = (node, values) => {
      node.style.setProperty("all", "initial", "important");
      for (const [key, value] of Object.entries(values)) {
        node.style.setProperty(key, value, "important");
      }
    };
    style(host, { position: "fixed", left: "0px", top: "0px", width: "256px", height: "256px",
      border: "0", margin: "0", padding: "0", transform: "none", zoom: "1", visibility: "hidden" });
    style(box, { position: "absolute", display: "block", width: "48px", height: "24px",
      border: "0", margin: "0", padding: "0", transform: "none", zoom: "1",
      "box-sizing": "content-box" });
    doc.body.append(host); host.append(box);
    const coordinates = ["x", "y", "width", "height"];
    const fields = [...coordinates, "left", "top", "right", "bottom"];
    try {
      // Return to the integer baseline: this checks reversibility, not just one disturbed sample.
      for (const [dx, dy] of [[0, 0], [0.25, 0], [0, 0.25], [0.25, 0.25], [0, 0]]) {
        box.style.setProperty("left", `${20 + dx}px`, "important");
        box.style.setProperty("top", `${40 + dy}px`, "important");
        const rect = box.getBoundingClientRect();
        const list = box.getClientRects();
        const repeated = box.getClientRects();
        const range = doc.createRange(); range.selectNode(box);
        const ranged = range.getBoundingClientRect(); range.detach();
        if (list.length !== 1 || repeated.length !== 1 || list.item(0) !== list[0]
          || box.offsetWidth !== 48 || box.offsetHeight !== 24) return false;
        for (const current of [rect, list[0], repeated[0], ranged]) {
          if (!coordinates.every((key) => Number.isFinite(current[key])
            && current[key] === rect[key])
            || current.width !== 48 || current.height !== 24) return false;
          if ((current.x !== 20 + dx) !== (dx !== 0)
            || (current.y !== 40 + dy) !== (dy !== 0)) return false;
          const json = current.toJSON();
          if (!fields.every((key) => json[key] === current[key])) return false;
        }
      }
      return true;
    } finally { host.remove(); }
  }
  async function geometricEvidence() {
    let frame;
    let timer;
    try {
      if (!inspect(window)) return false;
      frame = document.createElement("iframe"); frame.hidden = true;
      const loaded = new Promise((resolve) => {
        frame.onload = () => resolve(true);
        timer = setTimeout(() => resolve(false), 1000);
      });
      frame.src = "about:blank"; document.body.append(frame);
      return await loaded && inspect(frame.contentWindow);
    } catch { return false; }
    finally { clearTimeout(timer); frame?.remove(); }
  }
  function completionCount() {
    return new Promise((resolve) => {
      let peer;
      let timer;
      let done = false;
      let count = 0;
      const finish = () => {
        if (done) return;
        done = true; clearTimeout(timer);
        const complete = peer?.iceGatheringState === "complete";
        try { peer?.close(); } catch { /* No remote peer is connected. */ }
        resolve(complete ? count : null);
      };
      try {
        peer = new RTCPeerConnection();
        peer.createDataChannel("local-completion");
        peer.onicecandidate = (event) => { if (event.candidate) count += 1; else finish(); };
        peer.onicegatheringstatechange = () => {
          if (peer.iceGatheringState === "complete") finish();
        };
        timer = setTimeout(finish, 2200);
        peer.createOffer().then((offer) => {
          if (!done) return peer.setLocalDescription(offer);
          return undefined;
        }).catch(() => { count = -1; finish(); });
      } catch { count = -1; finish(); }
    });
  }
  if (await geometricEvidence()) return true;
  if (typeof RTCPeerConnection !== "function") return false;
  // Concurrent gathering changes the observed counts (including 4/6/6 misses).
  // Close each connection before creating the next; do not whitelist race outcomes.
  const counts = [];
  for (let attempt = 0; attempt < 3; attempt += 1) {
    counts.push(await completionCount());
  }
  return counts.filter((count) => count === 4).length >= 2;
}
window.detect_dolphin_anty = detect_dolphin_anty;
