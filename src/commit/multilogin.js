/* Paired adaptive measurements; returned attribute values are never inspected. */
async function detect_multilogin() {
  try {
    const started = performance.now();
    const expired = () => performance.now() - started > 3000;
    function batch(kind, count) {
      const begin = performance.now();
      for (let index = 0; index < count; index += 1) {
        if (kind === 0) void navigator.platform;
        else if (kind === 1) void screen.width;
        else void navigator.languages;
      }
      return performance.now() - begin;
    }
    const positive = [];
    for (let round = 0; round < 5; round += 1) {
      await new Promise((resolve) => setTimeout(resolve, 0));
      if (expired()) return false;
      let count = 16;
      let measured;
      while (count <= 128) {
        const leading = batch(round % 2 ? 1 : 2, count);
        if (expired()) return false;
        const target = batch(0, count);
        if (expired()) return false;
        const trailing = batch(round % 2 ? 2 : 1, count);
        if (expired()) return false;
        measured = { target, control: Math.max(leading, trailing, 0.05) };
        // Short batches handle expensive bridges; longer ones resolve smaller delays.
        if (target >= 4 || count === 128) break;
        count *= 2;
      }
      positive.push(measured.target >= 4 && measured.target >= measured.control * 8);
      if (positive.filter(Boolean).length + 4 - round < 4) return false;
    }
    return !expired() && positive.filter(Boolean).length >= 4;
  } catch {
    return false;
  }
}
window.detect_multilogin = detect_multilogin;
