/* Observe a modal lifecycle through an owned frame and message port. */
(() => {
  let observation;
  async function inspectMode() {
    const frame = document.createElement("iframe");
    const channel = new MessageChannel();
    const timeline = [];
    const original = { url: location.href, state: history.state, length: history.length, document };
    let verdict;
    let engaged = false;
    let navigationDone = false;
    let loadTimer;
    const sleep = (time) => new Promise((resolve) => setTimeout(resolve, time));
    async function waitFor(predicate, limit) {
      const start = performance.now();
      while (!predicate() && performance.now() - start < limit) await sleep(25);
      return predicate();
    }
    async function dismiss() {
      if (navigationDone) return;
      navigationDone = true;
      const temporary = new URL(original.url);
      temporary.hash = temporary.hash === "#mode-probe" ? "#mode-probe-end" : "#mode-probe";
      let timer;
      let listener;
      try {
        await new Promise((resolve) => {
          listener = (event) => { if (event.newURL === temporary.href) resolve(); };
          addEventListener("hashchange", listener);
          timer = setTimeout(resolve, 700);
          location.replace(temporary.href);
        });
      } finally {
        clearTimeout(timer);
        removeEventListener("hashchange", listener);
        history.replaceState(original.state, "", original.url);
      }
    }
    channel.port1.onmessage = ({ data }) => {
      if (["online", "before", "after", "return", "error"].includes(data)) timeline.push(data);
    };
    try {
      frame.sandbox = "allow-scripts allow-modals";
      frame.style.cssText = "position:fixed;left:-1024px;width:2px;height:2px;border:0";
      const loaded = new Promise((resolve) => {
        frame.onload = () => resolve(true);
        loadTimer = setTimeout(() => resolve(false), 2500);
      });
      frame.srcdoc = `<!doctype html><title>Mode check</title><script>
window.onmessage = function(message) {
  if (message.source !== parent || !message.ports[0]) return;
  const port = message.ports[0];
  onbeforeprint = () => port.postMessage("before");
  onafterprint = () => port.postMessage("after");
  port.onmessage = () => {
    try { print(); port.postMessage("return"); }
    catch { port.postMessage("error"); }
  };
  port.postMessage("online");
  window.onmessage = null;
};
</script>`;
      document.body.append(frame);
      if (!await loaded) throw Error("Mode frame unavailable");
      clearTimeout(loadTimer);
      frame.contentWindow.postMessage(null, "*", [channel.port2]);
      if (!await waitFor(() => timeline.includes("online"), 800)) {
        throw Error("Mode channel unavailable");
      }
      engaged = true;
      channel.port1.postMessage(null);
      await waitFor(() => timeline.includes("return") || timeline.includes("error"), 1400);
      const beforeDismiss = timeline.slice();
      await dismiss();
      if (!await waitFor(() => timeline.includes("return") || timeline.includes("error"), 1800)) {
        throw Error("Mode lifecycle incomplete");
      }
      await sleep(200);
      if (timeline.includes("error") || !timeline.includes("before")) {
        throw Error("Mode lifecycle unsupported");
      }
      const before = beforeDismiss.indexOf("before");
      const returned = beforeDismiss.indexOf("return");
      verdict = returned >= 0 && before >= 0 && before < returned
        && !beforeDismiss.includes("after");
    } finally {
      try {
        if (engaged) await dismiss();
      } finally {
        clearTimeout(loadTimer);
        channel.port1.close();
        channel.port2.close();
        frame.remove();

      }
    }
    if (location.href !== original.url || history.length !== original.length
      || document !== original.document || frame.isConnected) {
      throw Error("Mode cleanup failed");
    }
    return verdict;
  }
  async function pendingPrompt() {
    let port;
    let deadline;
    try {
      if (!window.isSecureContext || typeof Notification !== "function"
        || Notification.permission !== "default"
        || navigator.userActivation?.isActive) return false;
      const wait = (ms) => new Promise((resolve) => {
        deadline = setTimeout(resolve, ms);
      });
      const state = await Promise.race([
        navigator.permissions.query({ name: "notifications" }), wait(300),
      ]);
      clearTimeout(deadline);
      if (state?.state !== "prompt") return false;
      const prompt = Notification.requestPermission();
      if (typeof prompt?.then !== "function") return false;
      let settled = false;
      prompt.then(() => { settled = true; }, () => { settled = true; });
      let ticks = 0;
      port = new MessageChannel();
      port.port1.onmessage = () => { ticks += 1; if (ticks < 3) port.port2.postMessage(null); };
      port.port2.postMessage(null);
      await wait(500);
      if (settled || ticks !== 3 || Notification.permission !== "default"
        || state.state !== "prompt") {
        return false;
      }
      const confirmed = await Promise.race([
        navigator.permissions.query({ name: "notifications" }), wait(300),
      ]);
      return confirmed?.state === "prompt";
    } catch { return false; }
    finally { clearTimeout(deadline); port?.port1.close(); port?.port2.close(); }
  }
  function detect_headless() {
    if (!observation) observation = (async () => {
      // This print API advertises a callback-based lifecycle. The modal probe below
      // cannot cancel its preview reliably; never open it and rely on a timer.
      // Unsupported is distinct from either a headed or a headless observation.
      if ("mozPrintCallback" in document.createElement("canvas")) {
        throw Error("Mode probe unsupported: callback-based print lifecycle");
      }
      if (await pendingPrompt()) return false;
      return inspectMode();
    })().catch((error) => {
      observation = undefined;
      throw error;
    });
    return observation;
  }
  window.detect_headless = detect_headless;
})();
