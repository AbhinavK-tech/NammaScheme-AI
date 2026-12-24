/*
 * NammaScheme AI – Minimal Vanilla JavaScript
 * Features:
 *   1. Online / Offline status indicator & localStorage scheme caching
 *   2. Service Worker registration for patchy-internet reliability
 *   3. Grounded AI chat client with retry states
 *   4. Optional Web Speech API voice input & Text-to-Speech output
 *   5. Device-local document checklist persistence
 */

(function () {
  "use strict";

  const TXT = window.NAMMA_TEXT || {};
  const LANG = TXT.lang || "en";
  const CACHE_KEY = "nammascheme_cache_" + LANG;
  const CHECKLIST_KEY = "nammascheme_checklist_v1";

  // -------------------------------------------------------------------------
  // 1. Register Service Worker for offline caching
  // -------------------------------------------------------------------------
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {
        // Silent fail — app continues working normally without SW
      });
    });
  }

  // -------------------------------------------------------------------------
  // 2. Connectivity Status & Scheme Caching (localStorage)
  // -------------------------------------------------------------------------
  const connBadge = document.getElementById("connBadge");
  const connText = document.getElementById("connText");
  const offlineBanner = document.getElementById("offlineBanner");
  const offlineBannerMeta = document.getElementById("offlineBannerMeta");

  function readCache() {
    try {
      const raw = localStorage.getItem(CACHE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_e) {
      return null;
    }
  }

  function updateConnectivityUI() {
    const online = navigator.onLine;
    if (connBadge && connText) {
      connBadge.classList.toggle("offline", !online);
      connText.textContent = online ? (TXT.onlineStatus || "Online") : (TXT.offlineStatus || "Offline");
    }
    if (offlineBanner) {
      offlineBanner.classList.toggle("d-none", online);
      if (!online && offlineBannerMeta) {
        const cached = readCache();
        if (cached && cached.savedAt) {
          offlineBannerMeta.textContent =
            (TXT.cachedNotice || "Cached on") + " " + cached.savedAt + ". " + (TXT.cachedWarning || "");
        } else {
          offlineBannerMeta.textContent = TXT.cachedWarning || "";
        }
      }
    }
  }

  async function saveSchemesOffline(showFeedback) {
    const statusEl = document.getElementById("offlineSaveStatus");
    try {
      const res = await fetch("/api/schemes?lang=" + encodeURIComponent(LANG));
      if (!res.ok) throw new Error("Failed to fetch schemes");
      const data = await res.json();
      const savedAt = new Date().toLocaleString();
      localStorage.setItem(CACHE_KEY, JSON.stringify({ savedAt: savedAt, schemes: data.schemes || [] }));
      if (showFeedback && statusEl) {
        const btn = document.getElementById("saveOfflineBtn");
        statusEl.textContent = (btn && btn.dataset.savedMsg) || "Saved offline!";
      }
    } catch (_e) {
      if (showFeedback && statusEl) {
        statusEl.textContent = "Could not refresh offline copy right now.";
      }
    }
  }

  window.addEventListener("online", updateConnectivityUI);
  window.addEventListener("offline", updateConnectivityUI);
  updateConnectivityUI();

  const saveOfflineBtn = document.getElementById("saveOfflineBtn");
  if (saveOfflineBtn) {
    saveOfflineBtn.addEventListener("click", function () {
      saveSchemesOffline(true);
    });
  }

  // Silently cache latest verified schemes when online so offline mode is ready
  if (navigator.onLine) {
    saveSchemesOffline(false);
  }

  // -------------------------------------------------------------------------
  // 3. Text-to-Speech Helper (Browser SpeechSynthesis)
  // -------------------------------------------------------------------------
  let currentUtterance = null;
  function speakText(text, btn, overrideLocale) {
    if (!("speechSynthesis" in window)) {
      if (btn) btn.textContent = "Audio unavailable";
      return;
    }
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      if (currentUtterance && btn) {
        btn.textContent = "🔊 " + (TXT.listenBtn || "Listen");
        currentUtterance = null;
        return;
      }
    }
    const cleanText = String(text || "").replace(/https?:\/\/\S+/g, "").slice(0, 900);
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.lang = overrideLocale || TXT.speechLocale || "en-IN";
    utter.rate = 0.92; // Slightly slower for clarity
    currentUtterance = utter;
    if (btn) btn.textContent = "⏹ " + (TXT.stopListenBtn || "Stop");
    utter.onend = function () {
      if (btn) btn.textContent = "🔊 " + (TXT.listenBtn || "Listen");
      currentUtterance = null;
    };
    window.speechSynthesis.speak(utter);
  }

  document.querySelectorAll(".speak-summary-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      speakText(btn.dataset.speakText || "", btn);
    });
  });

  // -------------------------------------------------------------------------
  // 4. Device-Local Document Checklist Persistence
  // -------------------------------------------------------------------------
  const docChecks = document.querySelectorAll(".doc-check");
  if (docChecks.length > 0) {
    let savedChecks = {};
    try {
      savedChecks = JSON.parse(localStorage.getItem(CHECKLIST_KEY) || "{}");
    } catch (_e) {
      savedChecks = {};
    }
    docChecks.forEach(function (checkbox) {
      const key = checkbox.dataset.docKey;
      if (savedChecks[key]) checkbox.checked = true;
      checkbox.addEventListener("change", function () {
        savedChecks[key] = checkbox.checked;
        try {
          localStorage.setItem(CHECKLIST_KEY, JSON.stringify(savedChecks));
        } catch (_e) {
          // Ignore storage quota errors
        }
      });
    });
  }

  // -------------------------------------------------------------------------
  // 5. AI Chat Assistant & Optional Voice Input
  // -------------------------------------------------------------------------
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatMessages = document.getElementById("chatMessages");
  const sendChatBtn = document.getElementById("sendChatBtn");
  const voiceBtn = document.getElementById("voiceBtn");
  const voiceStatus = document.getElementById("voiceStatus");

  function statusLabel(code) {
    if (code === "potential_match") return TXT.statusPotential || "Potential Match";
    if (code === "more_info_needed") return TXT.statusMoreInfo || "More Info Needed";
    return TXT.statusUnlikely || "Unlikely Match";
  }

  function renderAssistantText(container, rawText) {
    const text = String(rawText || "")
      .replace(/\\&amp;/g, "&")
      .replace(/&amp;/g, "&");

    const tokenPattern =
      /\[([^\]]+)\]\((https?:\/\/[^\s)]+|\/[^)\s]*)\)|\*\*([^*]+)\*\*|\*([^*]+)\*/g;

    function appendPlainText(value) {
      const parts = value.split("\n");

      parts.forEach(function (part, index) {
        if (index > 0) {
          container.appendChild(document.createElement("br"));
        }

        container.appendChild(document.createTextNode(part));
      });
    }

    let lastIndex = 0;
    let match;

    while ((match = tokenPattern.exec(text)) !== null) {
      appendPlainText(text.slice(lastIndex, match.index));

      if (match[1] !== undefined) {
        const link = document.createElement("a");

        try {
          const url = new URL(match[2], window.location.origin);

          if (
            url.protocol === "https:" ||
            (url.origin === window.location.origin &&
              match[2].startsWith("/"))
          ) {
            link.href = url.href;
            link.textContent = match[1];
            link.rel = "noopener noreferrer";

            if (url.origin !== window.location.origin) {
              link.target = "_blank";
            }

            container.appendChild(link);
          } else {
            appendPlainText(match[0]);
          }
        } catch (_e) {
          appendPlainText(match[0]);
        }
      } else if (match[3] !== undefined) {
        const strong = document.createElement("strong");
        strong.textContent = match[3];
        container.appendChild(strong);
      } else if (match[4] !== undefined) {
        const italic = document.createElement("em");
        italic.textContent = match[4];
        container.appendChild(italic);
      }

      lastIndex = tokenPattern.lastIndex;
    }

    appendPlainText(text.slice(lastIndex));
  }

  function appendBubble(role, text, options) {
    if (!chatMessages) return null;
    const opts = options || {};
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble " + role + (opts.warning ? " warning" : "");

    const meta = document.createElement("div");
    meta.className = "bubble-meta";
    meta.textContent = opts.meta || (role === "user" ? "You" : "NammaScheme AI");
    bubble.appendChild(meta);

    const body = document.createElement("div");
    body.className = "bubble-text";
    renderAssistantText(body, text);
    bubble.appendChild(body);

    // Attach grounded scheme mini-cards
    if (Array.isArray(opts.schemes) && opts.schemes.length > 0) {
      opts.schemes.forEach(function (s) {
        const card = document.createElement("div");
        card.className = "chat-scheme-mini";

        const titleRow = document.createElement("div");
        titleRow.className = "d-flex justify-content-between align-items-start gap-2 flex-wrap";
        const strong = document.createElement("strong");
        strong.textContent = s.name;
        const badge = document.createElement("span");
        badge.className = "status-badge " + (s.status || "more_info_needed");
        badge.textContent = statusLabel(s.status);
        titleRow.appendChild(strong);
        titleRow.appendChild(badge);
        card.appendChild(titleRow);

        const ben = document.createElement("div");
        ben.className = "small text-muted mt-1";
        ben.textContent = s.benefits;
        card.appendChild(ben);

        const links = document.createElement("div");
        links.className = "d-flex gap-3 flex-wrap mt-2 small";
        const detailsLink = document.createElement("a");
        detailsLink.href = "/scheme/" + encodeURIComponent(s.scheme_id) + "?lang=" + encodeURIComponent(LANG);
        detailsLink.textContent = (TXT.viewDetails || "Details") + " →";
        const portalLink = document.createElement("a");
        portalLink.href = s.application_url;
        portalLink.target = "_blank";
        portalLink.rel = "noopener noreferrer";
        portalLink.textContent = "Official Portal ↗";
        links.appendChild(detailsLink);
        links.appendChild(portalLink);
        card.appendChild(links);

        bubble.appendChild(card);
      });
    }

    // Add Listen (TTS) button on bot replies
    if (role === "bot" && !opts.loading) {
      const actions = document.createElement("div");
      actions.className = "mt-2 d-flex gap-2 align-items-center flex-wrap";
      const listenBtn = document.createElement("button");
      listenBtn.type = "button";
      listenBtn.className = "btn btn-sm btn-outline-secondary";
      listenBtn.textContent = "🔊 " + (TXT.listenBtn || "Listen");
      listenBtn.addEventListener("click", function () {
        speakText(text, listenBtn, opts.replyLocale || TXT.speechLocale);
      });
      actions.appendChild(listenBtn);

      if (opts.retryFn) {
        const retryBtn = document.createElement("button");
        retryBtn.type = "button";
        retryBtn.className = "btn btn-sm btn-outline-primary";
        retryBtn.textContent = TXT.retryBtn || "Retry";
        retryBtn.addEventListener("click", opts.retryFn);
        actions.appendChild(retryBtn);
      }
      bubble.appendChild(actions);
    }

    chatMessages.appendChild(bubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return bubble;
  }

  function offlineChatFallback(question) {
    const cached = readCache();
    if (!cached || !Array.isArray(cached.schemes) || cached.schemes.length === 0) {
      return {
        answer: "You appear to be offline and no cached schemes are saved yet. Connect once to download scheme details.",
        schemes: [],
      };
    }
    const q = question.toLowerCase();
    const matches = cached.schemes.filter(function (s) {
      const blob = (
        (s.scheme_name || "") + " " +
        (s.display_name || "") + " " +
        (s.category || "") + " " +
        (s.keywords || []).join(" ")
      ).toLowerCase();
      return q.split(/\s+/).some(function (word) {
        return word.length >= 3 && blob.indexOf(word) !== -1;
      });
    });
    const list = (matches.length ? matches : cached.schemes).slice(0, 3);
    return {
      answer:
        "Offline Mode (showing cached schemes saved on " + cached.savedAt + " — NOT live AI):\n" +
        list.map(function (s, i) {
          return (i + 1) + ". " + (s.display_name || s.scheme_name) + " — " + (s.display_benefits || s.benefits);
        }).join("\n"),
      schemes: list.map(function (s) {
        return {
          scheme_id: s.scheme_id,
          name: s.display_name || s.scheme_name,
          benefits: s.display_benefits || s.benefits,
          application_url: s.application_url,
          status: "more_info_needed",
        };
      }),
    };
  }

  async function sendChatMessage(rawMessage) {
    const message = (rawMessage || "").trim();
    if (!message || !chatMessages) return;

    appendBubble("user", message);
    if (chatInput) chatInput.value = "";
    if (sendChatBtn) sendChatBtn.disabled = true;

    const loadingBubble = appendBubble("bot", "Thinking...", { loading: true, meta: "NammaScheme AI" });

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: message, lang: LANG }),
      });
      const data = await res.json();
      if (loadingBubble) loadingBubble.remove();

      if (!res.ok) {
        appendBubble("bot", data.error || "Something went wrong. Please try again.", {
          warning: true,
          retryFn: function () {
            sendChatMessage(message);
          },
        });
        return;
      }

      const metaParts = [data.mode_label || "NammaScheme AI"];
      if (data.pipeline && data.pipeline.detected_language) {
        metaParts.push("Detected: " + data.pipeline.detected_language);
      }

      appendBubble("bot", data.answer || "", {
        meta: metaParts.join(" • "),
        warning: Boolean(data.privacy_warning),
        schemes: data.schemes || [],
        replyLocale: data.reply_locale || (voiceLangSelect && voiceLangSelect.value) || TXT.speechLocale,
      });
    } catch (_err) {
      if (loadingBubble) loadingBubble.remove();
      const offline = offlineChatFallback(message);
      appendBubble("bot", offline.answer, {
        meta: "Offline Cached Lookup (NOT Live AI)",
        schemes: offline.schemes,
        retryFn: function () {
          sendChatMessage(message);
        },
      });
    } finally {
      if (sendChatBtn) sendChatBtn.disabled = false;
      if (chatInput) chatInput.focus();
    }
  }

  if (chatForm) {
    chatForm.addEventListener("submit", function (e) {
      e.preventDefault();
      sendChatMessage(chatInput ? chatInput.value : "");
    });

    // Quick starter prompt buttons
    document.querySelectorAll(".quick-ask-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        sendChatMessage(btn.dataset.prompt || "");
      });
    });

    // Allow Enter to send (Shift+Enter for new line)
    if (chatInput) {
      chatInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          sendChatMessage(chatInput.value);
        }
      });
    }

    // Voice Input (Browser Web Speech API with diagnostics & graceful text fallback)
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const voiceLangSelect = document.getElementById("voiceLangSelect");

    function setVoiceMessage(msg, isError) {
      if (!voiceStatus) return;
      voiceStatus.textContent = msg || "";
      voiceStatus.classList.toggle("text-danger", Boolean(isError));
      voiceStatus.classList.toggle("text-muted", !isError);
    }

    function explainVoiceError(code) {
      switch (code) {
        case "not-allowed":
        case "service-not-allowed":
          return "Microphone permission blocked. Allow mic access in your browser address bar & OS privacy settings, then try again.";
        case "audio-capture":
          return "No microphone found or it is being used by another app. Check your mic device and try again.";
        case "no-speech":
          return "No speech detected. Speak clearly close to the microphone and try again.";
        case "network":
          return "Voice recognition network error. Chrome/Edge Web Speech needs internet access to the browser speech service (Brave/offline mode may block it). You can type your question instead.";
        case "language-not-supported":
          return "Selected voice language is not supported in this browser. Try switching Voice language to English (India) or type below.";
        case "aborted":
          return "Voice capture stopped.";
        default:
          return "Voice error (" + (code || "unknown") + "). Please type your question below.";
      }
    }

    function setVoiceButtonState(listening) {
      if (!voiceBtn) return;
      voiceBtn.classList.toggle("recording", listening);
      voiceBtn.setAttribute("aria-pressed", listening ? "true" : "false");
      voiceBtn.textContent = "";
      if (listening) {
        voiceBtn.appendChild(document.createTextNode("⏹ " + (TXT.stopListenBtn || "Stop")));
      } else {
        voiceBtn.appendChild(document.createTextNode("🎤 "));
        const label = document.createElement("span");
        label.className = "d-none d-sm-inline";
        label.textContent = TXT.voiceBtn || "Speak";
        voiceBtn.appendChild(label);
      }
    }

    if (voiceBtn) {
      if (!window.isSecureContext && location.hostname !== "localhost" && location.hostname !== "127.0.0.1") {
        voiceBtn.disabled = true;
        if (voiceLangSelect) voiceLangSelect.disabled = true;
        setVoiceMessage(
          "Voice input requires HTTPS or http://localhost (http://127.0.0.1). Current URL is not a secure context.",
          true
        );
      } else if (!SpeechRecognition) {
        voiceBtn.disabled = true;
        if (voiceLangSelect) voiceLangSelect.disabled = true;
        setVoiceMessage(
          (TXT.voiceUnsupported || "Voice input is not supported on this browser.") +
            " Use Google Chrome or Microsoft Edge for voice input.",
          true
        );
      } else {
        let recognition = null;
        let isListening = false;
        let finalTranscript = "";
        let lastError = null;
        let baseInputText = "";

        function stopListening() {
          if (recognition && isListening) {
            try {
              recognition.stop();
            } catch (_e) {
              // Ignore stop errors if already ended
            }
          }
        }

        function startListening() {
          if (!navigator.onLine) {
            setVoiceMessage("Voice recognition needs internet access in most browsers. You can type while offline.", true);
            return;
          }

          // Stop any active text-to-speech playback so the mic does not record it
          if ("speechSynthesis" in window && window.speechSynthesis.speaking) {
            window.speechSynthesis.cancel();
          }

          finalTranscript = "";
          lastError = null;
          baseInputText = chatInput && chatInput.value.trim() ? chatInput.value.trim() + " " : "";

          try {
            recognition = new SpeechRecognition();
            recognition.lang = (voiceLangSelect && voiceLangSelect.value) || TXT.speechLocale || "en-IN";
            recognition.interimResults = true;
            recognition.continuous = false;
            recognition.maxAlternatives = 1;

            recognition.onstart = function () {
              isListening = true;
              setVoiceButtonState(true);
              setVoiceMessage(TXT.voiceListening || "Listening... tap Stop when done.", false);
            };

            recognition.onresult = function (event) {
              let interimTranscript = "";
              for (let i = event.resultIndex; i < event.results.length; i++) {
                const piece = event.results[i][0].transcript;
                if (event.results[i].isFinal) {
                  finalTranscript += piece;
                } else {
                  interimTranscript += piece;
                }
              }
              const combined = (finalTranscript + interimTranscript).trim();
              if (chatInput && combined) {
                chatInput.value = baseInputText + combined;
              }
            };

            recognition.onerror = function (event) {
              lastError = event.error || "unknown";
              setVoiceMessage(explainVoiceError(lastError), true);
            };

            recognition.onend = function () {
              isListening = false;
              setVoiceButtonState(false);
              if (!lastError) {
                const currentText = chatInput ? chatInput.value.trim() : "";
                if (finalTranscript.trim() || (currentText && currentText !== baseInputText.trim())) {
                  setVoiceMessage("Voice captured! Review and tap Send.", false);
                } else {
                  setVoiceMessage(explainVoiceError("no-speech"), false);
                }
              }
              recognition = null;
            };

            recognition.start();
          } catch (err) {
            isListening = false;
            setVoiceButtonState(false);
            setVoiceMessage("Could not start microphone: " + (err && err.message ? err.message : "unknown error"), true);
          }
        }

        voiceBtn.addEventListener("click", function () {
          if (isListening) {
            stopListening();
          } else {
            startListening();
          }
        });
      }
    }
  }
})();
