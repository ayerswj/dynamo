// ==UserScript==
// @name         Handshake Claim Sniper
// @namespace    handshake-local
// @version      1.0.0
// @description  Claims the first available fellow task on the Handshake AI board, then stops.
// @author       local
// @match        https://ai.joinhandshake.com/fellow/*/tasks*
// @match        https://ai.joinhandshake.com/fellow/*/tasks/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==

/*
  INSTALL (Chrome + Tampermonkey)
  1. Install Tampermonkey: https://www.tampermonkey.net/
  2. Tampermonkey → Dashboard → + → paste this entire file → File → Save
  3. Open https://ai.joinhandshake.com/fellow/<project-id>/tasks while logged in
  4. DevTools Console should show: [claim-sniper] armed
  5. Leave the tab open (prefer not fully sleeping/discarded). Script claims once, beeps, then stops.

  TIP: If Chrome throttles a background tab, pin the tab or keep the window visible.
*/

(function () {
  "use strict";

  // ——— Config (edit these) ———
  const CONFIG = {
    /** How often to scan the DOM for a Claim control (ms). */
    POLL_MS: 1500,
    /** Full page reload cadence when no Claim button is visible (ms). */
    RELOAD_MS: 9000,
    /** Play a short beep when a claim is attempted. */
    SOUND_ON_CLAIM: true,
    /** Show an alert() after claiming so you notice even if tab is quiet. */
    ALERT_ON_CLAIM: true,
    /**
     * Optional category/title filters. Empty = claim anything.
     * Match is case-insensitive substring against the Claim button's row text.
     * Example: ["systems", "hardware"]
     */
    CATEGORY_ALLOWLIST: [],
    /**
     * Optional API claim override. Leave null to rely on DOM click.
     * If you capture a claim request in Network, you can paste it here, e.g.:
     * { method: "POST", url: "https://…", body: "{\"taskId\":\"…\"}", headers: { "content-type": "application/json" } }
     * body may include "{{id}}" which is replaced with a discovered task id when available.
     */
    CLAIM_REQUEST: null,
  };

  const LOG = (...args) => console.log("[claim-sniper]", ...args);
  const WARN = (...args) => console.warn("[claim-sniper]", ...args);

  const STOP_KEY = "handshakeClaimSniperStopped";
  const LEARNED_CLAIM_KEY = "handshakeClaimSniperLearnedClaim";

  let stopped = sessionStorage.getItem(STOP_KEY) === "1";
  let claiming = false;
  let lastReloadAt = Date.now();
  let pollTimer = null;
  let observer = null;

  function stop(reason) {
    if (stopped) return;
    stopped = true;
    sessionStorage.setItem(STOP_KEY, "1");
    claiming = false;
    if (pollTimer) clearInterval(pollTimer);
    if (observer) observer.disconnect();
    LOG("stopped:", reason);
  }

  function beep() {
    if (!CONFIG.SOUND_ON_CLAIM) return;
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      const ctx = new Ctx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = 880;
      gain.gain.value = 0.08;
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      setTimeout(() => {
        osc.stop();
        ctx.close();
      }, 180);
    } catch (_) {
      /* ignore */
    }
  }

  function notify(msg) {
    beep();
    LOG(msg);
    if (CONFIG.ALERT_ON_CLAIM) {
      try {
        alert(msg);
      } catch (_) {
        /* ignore */
      }
    }
  }

  function normalizeText(el) {
    return (el.innerText || el.textContent || el.getAttribute("aria-label") || "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function isVisible(el) {
    if (!el || !(el instanceof Element)) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function isEnabled(el) {
    if (el.disabled) return false;
    if (el.getAttribute("aria-disabled") === "true") return false;
    if (el.hasAttribute("disabled")) return false;
    return true;
  }

  function isClaimLabel(text) {
    const t = text.trim();
    return /^claim$/i.test(t) || /^claim\s+task$/i.test(t) || /^claim\s+now$/i.test(t);
  }

  function rowTextFor(el) {
    const row =
      el.closest("tr") ||
      el.closest('[role="row"]') ||
      el.closest("li") ||
      el.closest('[class*="row" i]') ||
      el.parentElement;
    return normalizeText(row || el);
  }

  function allowlisted(rowText) {
    const list = CONFIG.CATEGORY_ALLOWLIST || [];
    if (!list.length) return true;
    const lower = rowText.toLowerCase();
    return list.some((needle) => lower.includes(String(needle).toLowerCase()));
  }

  function findClaimControls() {
    const candidates = [
      ...document.querySelectorAll("button, a, [role='button'], input[type='button'], input[type='submit']"),
    ];
    const out = [];
    for (const el of candidates) {
      if (!isVisible(el) || !isEnabled(el)) continue;
      const label = normalizeText(el);
      if (!isClaimLabel(label)) continue;
      const rowText = rowTextFor(el);
      if (!allowlisted(rowText)) continue;
      out.push({ el, label, rowText });
    }
    return out;
  }

  function pageLooksLikeActiveClaim() {
    const body = (document.body && document.body.innerText) || "";
    return (
      /you already have an? active claim/i.test(body) ||
      /only one active claim/i.test(body) ||
      /release.*(before|to).*(claim|pick)/i.test(body)
    );
  }

  function findRefreshControl() {
    const nodes = [
      ...document.querySelectorAll("button, a, [role='button']"),
    ];
    for (const el of nodes) {
      if (!isVisible(el) || !isEnabled(el)) continue;
      const t = normalizeText(el);
      if (/^(refresh|reload)$/i.test(t) || /refresh\s+(list|tasks)/i.test(t)) {
        return el;
      }
    }
    return null;
  }

  function getLearnedClaim() {
    if (CONFIG.CLAIM_REQUEST) return CONFIG.CLAIM_REQUEST;
    try {
      const raw = sessionStorage.getItem(LEARNED_CLAIM_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  function rememberClaimRequest(req) {
    try {
      sessionStorage.setItem(LEARNED_CLAIM_KEY, JSON.stringify(req));
      LOG("learned claim request shape:", req.method, req.url);
    } catch (_) {
      /* ignore */
    }
  }

  function looksLikeClaimUrl(url) {
    return /claim/i.test(url) || /assign/i.test(url) || /acquire/i.test(url);
  }

  function looksLikeClaimBody(body) {
    if (!body || typeof body !== "string") return false;
    return /claim/i.test(body) || /"action"\s*:\s*"claim"/i.test(body);
  }

  async function tryApiClaim() {
    const req = getLearnedClaim();
    if (!req || !req.url) return false;
    try {
      const headers = Object.assign({}, req.headers || {});
      const init = {
        method: req.method || "POST",
        credentials: "include",
        headers,
      };
      if (req.body != null && String(req.method || "POST").toUpperCase() !== "GET") {
        init.body = req.body;
      }
      LOG("API claim attempt →", init.method, req.url);
      const res = await fetch(req.url, init);
      if (res.ok) {
        notify("Claimed via API (HTTP " + res.status + "). Sniper stopped.");
        stop("api-claim-ok");
        return true;
      }
      WARN("API claim failed:", res.status, await res.text().catch(() => ""));
      return false;
    } catch (err) {
      WARN("API claim error:", err);
      return false;
    }
  }

  function clickClaim(control) {
    claiming = true;
    LOG("clicking Claim →", control.rowText.slice(0, 160));
    try {
      control.el.focus();
    } catch (_) {
      /* ignore */
    }
    control.el.click();
    notify("Claim clicked. Sniper stopped — confirm the task is yours on the board.");
    stop("dom-claim-clicked");
  }

  async function tick() {
    if (stopped || claiming) return;

    if (pageLooksLikeActiveClaim()) {
      notify("Active claim already detected. Sniper stopped.");
      stop("already-claimed");
      return;
    }

    const controls = findClaimControls();
    if (controls.length) {
      // Prefer API only when explicitly configured; DOM click is the reliable default.
      if (CONFIG.CLAIM_REQUEST) {
        const ok = await tryApiClaim();
        if (ok) return;
      }
      clickClaim(controls[0]);
      return;
    }

    const now = Date.now();
    if (now - lastReloadAt >= CONFIG.RELOAD_MS) {
      lastReloadAt = now;
      const refresh = findRefreshControl();
      if (refresh) {
        LOG("no Claim button — clicking page Refresh");
        refresh.click();
      } else {
        LOG("no Claim button — reloading page");
        location.reload();
      }
    }
  }

  function installNetworkSpies() {
    const origFetch = window.fetch;
    if (typeof origFetch === "function") {
      window.fetch = async function patchedFetch(input, init) {
        const url = typeof input === "string" ? input : (input && input.url) || "";
        const method = ((init && init.method) || (input && input.method) || "GET").toUpperCase();
        const body = init && init.body != null ? String(init.body) : "";
        const res = await origFetch.apply(this, arguments);
        try {
          if (method !== "GET" && (looksLikeClaimUrl(url) || looksLikeClaimBody(body))) {
            const headers = {};
            if (init && init.headers) {
              if (init.headers instanceof Headers) {
                init.headers.forEach((v, k) => {
                  headers[k] = v;
                });
              } else if (Array.isArray(init.headers)) {
                for (const [k, v] of init.headers) headers[k] = v;
              } else {
                Object.assign(headers, init.headers);
              }
            }
            rememberClaimRequest({ method, url, body: body || null, headers });
            if (res.ok && claiming) {
              LOG("claim network response OK:", res.status);
            }
          }
        } catch (_) {
          /* ignore */
        }
        return res;
      };
    }

    const XO = XMLHttpRequest.prototype.open;
    const XS = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url) {
      this.__csMethod = method;
      this.__csUrl = url;
      return XO.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function (body) {
      try {
        const method = String(this.__csMethod || "GET").toUpperCase();
        const url = String(this.__csUrl || "");
        const bodyStr = body != null ? String(body) : "";
        if (method !== "GET" && (looksLikeClaimUrl(url) || looksLikeClaimBody(bodyStr))) {
          rememberClaimRequest({
            method,
            url,
            body: bodyStr || null,
            headers: { "content-type": "application/json" },
          });
        }
      } catch (_) {
        /* ignore */
      }
      return XS.apply(this, arguments);
    };
  }

  function arm() {
    if (stopped) {
      LOG("previously stopped this tab session. Clear sessionStorage key", STOP_KEY, "or open a fresh tab to re-arm.");
      return;
    }

    installNetworkSpies();
    LOG("armed — polling every", CONFIG.POLL_MS, "ms; reload every", CONFIG.RELOAD_MS, "ms");

    observer = new MutationObserver(() => {
      if (!stopped && !claiming) tick();
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });

    pollTimer = setInterval(() => {
      tick();
    }, CONFIG.POLL_MS);

    tick();
  }

  // Expose tiny helpers for console debugging
  window.__claimSniper = {
    stop: () => stop("manual"),
    rearm: () => {
      sessionStorage.removeItem(STOP_KEY);
      stopped = false;
      claiming = false;
      location.reload();
    },
    scan: () => findClaimControls(),
    config: CONFIG,
  };

  arm();
})();
