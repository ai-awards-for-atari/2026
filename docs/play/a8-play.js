/* AI Awards for Atari: browser player for Atari 8-bit entries (runs inside the jsA8E page in play/a8/).
 * Loads the free Altirra ROMs, then runs the game in ?game= when the player clicks Play.
 * Only games hosted on this site (../../games/<entry>/<file>) are accepted.
 */
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  const game = params.get("game") || "";
  const title = (params.get("title") || "Atari game").slice(0, 80);
  const entry = (params.get("entry") || "").replace(/[^0-9]/g, "");
  const ok = /^\.\.\/\.\.\/games\/\d+\/[A-Za-z0-9_.-]+\.(xex|atr)$/i.test(game);

  const bar = document.createElement("div");
  bar.className = "aa-bar";
  const back = document.createElement("a");
  back.href = "../../";
  back.textContent = "← AI Awards for Atari";
  const name = document.createElement("strong");
  name.textContent = title;
  const help = document.createElement("span");
  help.className = "aa-help";
  help.textContent = "Arrow keys = joystick · Space or Alt/Option = fire · F2 Option, F3 Select, F4 Start";
  bar.append(back, name, help);
  if (entry) {
    const e = document.createElement("a");
    e.href = "https://github.com/ai-awards-for-atari/2026/issues/" + entry;
    e.textContent = "Entry #" + entry;
    bar.append(e);
  }
  document.body.prepend(bar);

  const cover = document.createElement("button");
  cover.className = "aa-cover";
  cover.type = "button";
  cover.disabled = true;
  cover.textContent = ok ? "Loading…" : "This game cannot be played here.";
  const viewport = document.querySelector(".screenViewport") || document.body;
  viewport.append(cover);
  if (!ok) return;
  document.title = title + " · AI Awards for Atari";

  const canvas = document.getElementById("screen");
  if (canvas) canvas.tabIndex = 0;

  // Space -> fire (the emulator's fire key is Left Alt)
  function forward(type, ev) {
    if (ev.code !== "Space" || !canvas) return;
    ev.preventDefault();
    canvas.dispatchEvent(new KeyboardEvent(type, { key: "Alt", code: "AltLeft", keyCode: 18, bubbles: true }));
  }
  window.addEventListener("keydown", (ev) => { if (!ev.repeat) forward("keydown", ev); }, true);
  window.addEventListener("keyup", (ev) => forward("keyup", ev), true);

  (async () => {
    try {
      const api = await window.A8EAutomation.whenReady();
      await api.media.loadOsRomFromUrl("roms/ALTIRRAOS-XL.ROM");
      await api.media.loadBasicRomFromUrl("roms/ALTIRRA-BASIC.ROM");
      cover.disabled = false;
      cover.textContent = "▶ Play " + title;
      cover.addEventListener("click", async () => {
        cover.disabled = true;
        cover.textContent = "Starting…";
        try {
          // BASIC off (PORTB $FF), as on a real XL started with OPTION held
          await api.dev.runXexFromUrl(game, { portB: 0xff, awaitEntry: false, start: true });
          cover.remove();
          if (canvas) canvas.focus();
        } catch (err) {
          cover.textContent = "Could not start the game: " + (err && err.message ? err.message : err);
        }
      });
      if (params.get("autostart") === "1") cover.click();  // used by the site's own test
    } catch (err) {
      cover.textContent = "The emulator did not start: " + (err && err.message ? err.message : err);
    }
  })();
})();
