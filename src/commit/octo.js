/* Differential test of zero-coordinate preservation in synthetic event factories. */
function detect_octo() {
  let isolated;
  try {
    isolated = document.createElement("iframe");
    isolated.hidden = true;
    (document.body || document.documentElement).append(isolated);
    for (const scope of [window, isolated.contentWindow]) {
      if (!scope || !scope.MouseEvent || !scope.PointerEvent) return false;
      for (let mask = 0; mask < 18; mask += 1) {
        const options = Object.fromEntries(
          ["screenX", "screenY", "clientX", "clientY"].map((key, index) =>
            [key, mask & (1 << index) ? [37, 41, 11, 13][index] : 0]),
        );
        if (mask >= 16) Object.assign(options, {
          screenX: -37, screenY: mask === 16 ? 0 : 41, clientX: -11, clientY: 13,
        });
        options.movementX = mask ? -3 : 0;
        options.movementY = mask ? 5 : 0;
        const vertical = options.screenY;
        const old = scope.document.createEvent("MouseEvents");
        old.initMouseEvent("mousemove", false, false, null, 0,
          options.screenX, vertical, options.clientX, options.clientY,
          false, false, false, false, 0, null);
        if (old.isTrusted !== false || old.view !== null) return false;
        if (old.screenY !== vertical || old.screenX !== options.screenX
          || old.clientX !== options.clientX || old.clientY !== options.clientY
          || old.movementX !== 0 || old.movementY !== 0) return false;
        const getter = Object.getOwnPropertyDescriptor(scope.MouseEvent.prototype, "screenX")?.get;
        if (typeof getter !== "function" || getter.call(old) !== options.screenX) return false;
        for (const factory of [scope.MouseEvent, scope.PointerEvent]) {
          const event = new factory("mousemove", options);
          if (event.isTrusted !== false || event.view !== null) return false;
          if (event.screenX !== old.screenX || event.clientX !== old.clientX
            || event.clientY !== old.clientY) return false;
          if (getter.call(event) !== options.screenX
            || event.movementX !== options.movementX
              || event.movementY !== options.movementY) return false;
          const changed = event.screenY !== old.screenY;
          if (!Number.isFinite(event.screenY) || changed !== (mask === 0)) return false;
          // Re-reading a constructed event must not create a new coordinate each time.
          const saved = event.screenY;
          if (event.screenY !== saved) return false;
        }
      }
    }
    return true;
  } catch {
    return false;
  } finally {
    isolated?.remove();
  }
}
window.detect_octo = detect_octo;
