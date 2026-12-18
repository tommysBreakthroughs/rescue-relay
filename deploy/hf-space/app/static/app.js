"use strict";

(function () {
  var state = {
    campaigns: [],
    impact: null,
    options: null,
    filter: "all",
    modal: null,
    pageLoad: performance.now()
  };

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function money(value, decimals) {
    var n = Number(value) || 0;
    var digits = typeof decimals === "number" ? decimals : (Math.abs(n) >= 100 ? 0 : 2);
    return new Intl.NumberFormat("en-US", {
      style: "currency", currency: "USD",
      minimumFractionDigits: digits, maximumFractionDigits: digits
    }).format(n);
  }

  function lsGet(key, fallback) {
    try {
      var raw = window.localStorage.getItem(key);
      return raw === null ? fallback : raw;
    } catch (err) { return fallback; }
  }
  function lsSet(key, value) {
    try { window.localStorage.setItem(key, String(value)); } catch (err) { /* private mode */ }
  }

  var toastTimer = null;
  function toast(message, isError) {
    var el = $("#toast");
    if (!el) return;
    el.textContent = message;
    el.classList.toggle("is-error", !!isError);
    el.classList.add("is-visible");
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { el.classList.remove("is-visible"); }, 3400);
  }

  async function api(path, options) {
    var response = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, options || {}));
    var data = {};
    try { data = await response.json(); } catch (err) { data = {}; }
    if (!response.ok) {
      var detail = data && data.detail ? data.detail : ("HTTP " + response.status);
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return data;
  }

  function donorInfo() {
    var count = Number(lsGet("rr_donor_count", 0)) || 0;
    var total = Number(lsGet("rr_donor_total", 0)) || 0;
    var last = Number(lsGet("rr_last_donation", 0)) || 0;
    var segment = "new";
    if (count > 0) {
      segment = (last && (Date.now() - last) > 30 * 86400000) ? "lapsed" : "returning";
    }
    return { count: count, total: total, segment: segment, priorAvg: count > 0 ? total / count : 0 };
  }

  function detectDevice() {
    if (window.matchMedia("(max-width: 720px)").matches) return "mobile";
    if (window.matchMedia("(max-width: 1100px)").matches) return "tablet";
    return "desktop";
  }

  function storedPreference() {
    var pref = lsGet("rr_pref", "");
    return (pref === "dog" || pref === "cat") ? pref : "";
  }

  function askQuery(campaign) {
    var donor = donorInfo();
    var pref = storedPreference();
    var ref = "campaign";
    try {
      var fromUrl = new URLSearchParams(window.location.search).get("ref");
      if (fromUrl === "social" || fromUrl === "email" || fromUrl === "direct") ref = fromUrl;
    } catch (err) { /* ignore */ }
    var params = new URLSearchParams({
      donor_segment: donor.segment,
      device: detectDevice(),
      referrer: ref,
      hour_local: String(new Date().getHours()),
      preference_match: (pref && pref === campaign.pet_type) ? "1" : "0",
      prior_avg_donation: String(donor.priorAvg || 0)
    });
    return params.toString();
  }

  function setupSelects() {
    var opts = state.options;
    if (!opts) return;
    var stateSelect = $("#petState");
    if (stateSelect) {
      stateSelect.innerHTML = opts.states.map(function (s) {
        return "<option value=\"" + s.id + "\">" + esc(s.name) + "</option>";
      }).join("");
      if (opts.states.some(function (s) { return s.id === 41326; })) stateSelect.value = "41326";
    }
    fillBreeds(307);
  }

  function fillBreeds(preferredId) {
    var opts = state.options;
    if (!opts) return;
    var species = $("#petType").value;
    var typeKey = species === "dog" ? "1" : "2";
    var breedSelect = $("#petBreed");
    var list = opts.breeds_by_type[typeKey] || opts.breeds_by_type[species] || [];
    var current = preferredId || Number(breedSelect.value) || 0;
    breedSelect.innerHTML = list.map(function (b) {
      return "<option value=\"" + b.id + "\">" + esc(b.name) + "</option>";
    }).join("");
    var fallback = species === "dog" ? 307 : 266;
    if (list.some(function (b) { return b.id === current; })) {
      breedSelect.value = String(current);
    } else if (list.some(function (b) { return b.id === fallback; })) {
      breedSelect.value = String(fallback);
    } else if (list.length) {
      breedSelect.value = String(list[0].id);
    }
  }

  function fillSample() {
    var sample = state.options && state.options.sample_form;
    if (!sample) return;
    var form = $("#relayForm");
    var map = {
      name: "petName", pet_type: "petType", age_months: "petAge", gender: "petGender",
      health: "petHealth", vaccinated: "petVaccinated", dewormed: "petDewormed",
      sterilized: "petSterilized", fee: "petFee", photos: "petPhotos", videos: "petVideos",
      state_id: "petState", maturity_size: "petSize", fur_length: "petFur",
      quantity: "petQuantity", description: "petDescription", goal_usd: "relayGoal",
      purpose: "relayPurpose", organization: "petOrganization"
    };
    Object.keys(map).forEach(function (key) {
      var el = $("#" + map[key]);
      if (el) el.value = sample[key] == null ? "" : sample[key];
    });
    fillBreeds(Number(sample.breed_id) || 0);
    if (sample.breed_id) $("#petBreed").value = String(sample.breed_id);
  }

  function updateHero() {
    var impact = state.impact;
    if (!impact) return;
    var total = $("#heroTotal"), donations = $("#heroDonations"), sponsor = $("#heroSponsor");
    var actions = $("#heroActions"), blocked = $("#heroBlocked");
    if (total) total.textContent = money(impact.total_raised, 0);
    if (donations) donations.textContent = money(impact.donations_total, 0);
    if (sponsor) sponsor.textContent = money(impact.sponsor_total, 0);
    if (actions) actions.textContent = String(impact.approved_actions);
    if (blocked) blocked.textContent = String(impact.blocked_actions);
  }

  function priorityClass(label) {
    var l = String(label || "").toLowerCase();
    if (l.indexOf("high") >= 0) return "pill-high";
    if (l.indexOf("medium") >= 0) return "pill-medium";
    return "pill-routine";
  }

  function renderPets() {
    var grid = $("#petGrid");
    var empty = $("#petEmpty");
    if (!grid) return;
    var list = state.campaigns.filter(function (c) { return state.filter === "all" || c.pet_type === state.filter; });
    grid.innerHTML = list.map(function (c) {
      var pct = Math.max(0, Math.min(100, Number(c.appeal_pct) || 0));
      return (
        "<article class=\"pet-card\" data-type=\"" + esc(c.pet_type) + "\">" +
          "<div class=\"pet-cover\">" +
            "<span class=\"pet-cover-badge\">" + esc(c.pet_type_label) + "</span>" +
            "<span class=\"pet-emoji\" aria-hidden=\"true\">" + esc(c.cover_emoji) + "</span>" +
          "</div>" +
          "<div class=\"pet-body\">" +
            "<div class=\"pet-topline\">" +
              "<div><h3 class=\"pet-name\">" + esc(c.name) + "</h3>" +
              "<p class=\"pet-meta\">" + esc(c.age_months) + " months · " + esc(c.breed_label) + "</p></div>" +
              "<span class=\"pill " + priorityClass(c.priority_label) + "\">" + esc(c.priority_label) + "</span>" +
            "</div>" +
            "<p class=\"pet-story\">" + esc(c.story) + "</p>" +
            "<div class=\"score-row\" title=\"Model estimate: chance this pet is adopted within 30 days (historical profiles).\">" +
              "<span class=\"score-label\">30-day appeal</span>" +
              "<span class=\"score-value\">" + pct.toFixed(0) + "%</span>" +
              "<span class=\"score-bar\"><span style=\"width:" + pct + "%\"></span></span>" +
            "</div>" +
            "<div class=\"pet-progress\">" +
              "<div class=\"progress-meta\"><span>" + money(c.total_raised, 0) + " raised</span><span>goal " + money(c.goal_usd, 0) + "</span></div>" +
              "<div class=\"progress-track\"><span style=\"width:" + Math.max(0, Math.min(100, Number(c.progress_pct) || 0)) + "%\"></span></div>" +
            "</div>" +
            "<div class=\"pet-footer\">" +
              "<span class=\"pet-org\">" + esc(c.organization || "Local rescue") + "</span>" +
              "<button class=\"open-btn\" type=\"button\" data-open=\"" + esc(c.id) + "\">Open relay →</button>" +
            "</div>" +
          "</div>" +
        "</article>"
      );
    }).join("");
    if (empty) empty.hidden = list.length > 0;
  }

  function renderLedger() {
    var body = $("#ledgerBody");
    if (!body || !state.impact) return;
    var rows = state.impact.ledger || [];
    if (!rows.length) {
      body.innerHTML = "<tr><td colspan=\"5\">No ledger entries yet. Open a relay and make a simulated gift.</td></tr>";
      return;
    }
    body.innerHTML = rows.map(function (row) {
      var isDonation = row.kind === "donation";
      var when = "";
      try { when = new Date(row.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric" }); } catch (err) { when = ""; }
      return (
        "<tr>" +
          "<td>" + esc(when) + "</td>" +
          "<td><span class=\"ledger-kind " + (isDonation ? "donation" : "sponsor_match") + "\">" +
            (isDonation ? "Donor gift" : "Sponsor match") + "</span></td>" +
          "<td>" + esc(row.pet_name) + "</td>" +
          "<td>" + esc(isDonation ? row.who : "Verified relay action") + "</td>" +
          "<td class=\"num ledger-amount\">" + money(row.amount, 2) + "</td>" +
        "</tr>"
      );
    }).join("");
  }

  function renderImpact() {
    var impact = state.impact;
    if (!impact) return;
    updateHero();
    var set = function (id, value) { var el = $("#" + id); if (el) el.textContent = value; };
    set("impactTotal", money(impact.total_raised, 0));
    set("impactDonations", money(impact.donations_total, 0));
    set("impactSponsor", money(impact.sponsor_total, 0));
    set("impactActions", String(impact.approved_actions));
    set("impactDonorCount", String(impact.donations_count));
    set("impactBlocked", String(impact.blocked_actions));
    set("impactCampaigns", String(impact.campaigns));
    set("sponsorRemaining", money(impact.sponsor_remaining, 2));
    set("sponsorName", impact.sponsor_name || "Demo sponsor");
    var fill = $("#sponsorMeterFill");
    if (fill) {
      var pct = impact.sponsor_pool_total ? 100 * impact.sponsor_remaining / impact.sponsor_pool_total : 0;
      fill.style.width = Math.max(0, Math.min(100, pct)).toFixed(1) + "%";
    }
    var card = impact.model_card || {};
    var adoption = card.adoption || {};
    var ask = card.ask_optimizer || {};
    var abuse = card.abuse_filter || {};
    set("metricAuc", Number(adoption.roc_auc || 0).toFixed(2));
    set("metricUplift", "+" + Number(ask.uplift_vs_fixed_25_pct || 0).toFixed(0) + "%");
    set("metricBestFixed", "+" + Number(ask.uplift_vs_best_fixed_pct || 0).toFixed(0) + "%");
    set("metricPrecision", Number(abuse.precision_at_threshold || 0).toFixed(2));
    var cost = impact.cost_model || {};
    set("costHosting", money(cost.hosting_usd_per_month || 0, 0));
    set("costApi", money(cost.paid_api_usd_per_1000_sessions || 0, 0));
    set("costInference", money(cost.cpu_inference_usd_per_1000_sessions || 0, 2));
    set("costRevenue", money(cost.expected_donation_revenue_usd || 0, 0));
    renderLedger();
  }

  function renderOwnerLinks() {
    var links = window.RESCUE_RELAY_LINKS || {};
    var map = { linkGithub: links.github, linkNotebook: links.notebook, linkVideo: links.video };
    Object.keys(map).forEach(function (id) {
      var el = $("#" + id);
      if (!el) return;
      if (map[id]) { el.href = map[id]; el.hidden = false; } else { el.hidden = true; }
    });
  }

  function renderAll() {
    renderPets();
    renderImpact();
  }

  async function refreshData() {
    var results = await Promise.all([api("/api/pets"), api("/api/impact")]);
    state.campaigns = results[0].campaigns || [];
    state.impact = results[1];
    renderAll();
  }

  function filterPets(filter) {
    state.filter = filter;
    $$(".filter-btn").forEach(function (btn) { btn.classList.toggle("is-active", btn.getAttribute("data-filter") === filter); });
    renderPets();
  }

  function loadingModal() {
    $("#modalContent").innerHTML =
      "<div class=\"result-placeholder\" style=\"padding:44px 8px\">" +
        "<div class=\"result-orbit\" aria-hidden=\"true\">🐾</div>" +
        "<h3>Opening the relay…</h3><p>Loading the pet, the model explanation and your personalised ask.</p>" +
      "</div>";
  }

  async function openModal(campaignId) {
    var modal = $("#modal");
    if (!modal) return;
    state.modal = { campaignId: campaignId, campaign: null, asks: null, selectedAsk: null, customAmount: 0, receipt: null, loading: true, busy: false };
    modal.hidden = false;
    document.body.style.overflow = "hidden";
    loadingModal();
    try {
      var campaignResponse = await api("/api/pets/" + encodeURIComponent(campaignId));
      state.modal.campaign = campaignResponse.campaign;
      await reloadAsks();
      state.modal.loading = false;
      var rec = (state.modal.asks.suggestions || []).filter(function (s) { return s.recommended; })[0] || (state.modal.asks.suggestions || [])[0];
      state.modal.selectedAsk = rec ? rec.ask : 25;
      renderModal();
      try { history.replaceState(null, "", "#pet=" + encodeURIComponent(campaignId)); } catch (err) { /* ignore */ }
    } catch (err) {
      state.modal.loading = false;
      $("#modalContent").innerHTML = "<div class=\"result-placeholder\"><h3>Could not open this relay.</h3><p>" + esc(err.message) + "</p></div>";
    }
  }

  function closeModal() {
    var modal = $("#modal");
    if (!modal) return;
    modal.hidden = true;
    document.body.style.overflow = "";
    state.modal = null;
    try { history.replaceState(null, "", window.location.pathname + window.location.search); } catch (err) { /* ignore */ }
  }

  async function reloadAsks() {
    if (!state.modal || !state.modal.campaign) return;
    var campaign = state.modal.campaign;
    state.modal.asks = await api("/api/campaigns/" + encodeURIComponent(campaign.id) + "/asks?" + askQuery(campaign));
  }

  function driverChips(campaign) {
    var drivers = campaign.drivers || [];
    if (!drivers.length) return "";
    return drivers.slice(0, 4).map(function (d) {
      var negative = d.direction === "lowers";
      return "<li class=\"" + (negative ? "negative" : "") + "\"><b>" + (negative ? "−" : "+") +
        esc(Math.abs(Number(d.contribution) || 0).toFixed(2)) + "</b> " + esc(d.label) + "</li>";
    }).join("");
  }

  function renderModal() {
    var m = state.modal;
    if (!m || !m.campaign) return;
    var campaign = m.campaign;
    var asks = m.asks || { suggestions: [], context: {} };
    var suggestions = asks.suggestions || [];
    var receipt = m.receipt
      ? "<div class=\"demo-banner\">Thank you! Your simulated gift of " + money(m.receipt, 2) + " is now in the ledger.</div>"
      : "";
    var pref = storedPreference();
    var progress = Math.max(0, Math.min(100, Number(campaign.progress_pct) || 0));
    var askButtons = suggestions.map(function (s) {
      var selected = Number(s.ask) === Number(m.selectedAsk) && !(m.customAmount > 0);
      return "<button type=\"button\" class=\"ask-option" + (selected ? " is-selected" : "") + "\" data-ask=\"" + s.ask + "\">" +
        "<strong>" + money(s.ask, 0) + "</strong>" +
        "<span>~" + (100 * Number(s.probability || 0)).toFixed(1) + "% give · EV " + money(s.expected_value, 2) + "</span>" +
        (s.recommended ? "<span class=\"ask-rec\">Model pick</span>" : "") +
      "</button>";
    }).join("");
    var supporters = "";
    var context = asks.context || {};
    if (context.donor_segment) {
      supporters = "<span class=\"ledger-tag\">" + (context.donor_segment === "returning" ? "Returning supporter" : context.donor_segment === "lapsed" ? "Lapsed supporter" : "New supporter") +
        (context.sponsor_match ? " · match on" : "") + "</span>";
    }
    var html =
      "<div class=\"modal-hero\">" +
        "<div class=\"modal-emoji " + esc(campaign.pet_type) + "\" aria-hidden=\"true\">" + esc(campaign.cover_emoji) + "</div>" +
        "<div>" +
          "<h3 class=\"modal-title\" id=\"modalTitle\">" + esc(campaign.name) + "</h3>" +
          "<p class=\"modal-sub\">" + esc(campaign.age_months) + " months · " + esc(campaign.breed_label) + " · " + esc(campaign.organization) + "</p>" +
          "<div class=\"badge-row\">" +
            "<span class=\"pill " + priorityClass(campaign.priority_label) + "\">" + esc(campaign.priority_label) + "</span>" +
            "<span class=\"ledger-tag\">30-day appeal " + esc(Number(campaign.appeal_pct || 0).toFixed(0)) + "%</span>" +
          "</div>" +
        "</div>" +
      "</div>" +
      "<p class=\"modal-story\">" + esc(campaign.story) + "</p>" +
      receipt +
      "<div class=\"modal-progress\">" +
        "<div class=\"modal-progress-top\"><span>" + money(campaign.total_raised, 0) + " raised of " + money(campaign.goal_usd, 0) + "</span><strong>" + progress.toFixed(0) + "%</strong></div>" +
        "<div class=\"meter-track\"><span style=\"width:" + progress + "%\"></span></div>" +
      "</div>" +
      "<div class=\"modal-section\">" +
        "<h4>Why this pet is in the relay</h4>" +
        "<p class=\"section-hint\">The appeal model estimates a " + esc(Number(campaign.appeal_pct || 0).toFixed(0)) + "% chance of adoption within 30 days. These are the strongest signals for this profile.</p>" +
        "<ul class=\"modal-driver-list\">" + driverChips(campaign) + "</ul>" +
      "</div>" +
      "<div class=\"modal-section\">" +
        "<div class=\"ledger-head\"><h4>Choose a gift</h4>" + supporters + "</div>" +
        "<p class=\"section-hint\">Simulated donor model · using a " + esc(context.donor_segment || "new") + " supporter context. Suggested amounts shift with the pet's appeal, a sponsor match and your history.</p>" +
        "<div class=\"pref-row\"><label for=\"prefSelect\">I usually support</label><select id=\"prefSelect\">" +
          "<option value=\"\">No preference</option>" +
          "<option value=\"dog\"" + (pref === "dog" ? " selected" : "") + ">Dogs</option>" +
          "<option value=\"cat\"" + (pref === "cat" ? " selected" : "") + ">Cats</option>" +
        "</select></div>" +
        "<div class=\"ask-grid\">" + askButtons + "</div>" +
        "<form id=\"donationForm\" class=\"donation-form\">" +
          "<label class=\"field\">Your name<input id=\"donorName\" name=\"donor_name\" maxlength=\"60\" placeholder=\"A friendly name\" value=\"" + esc(lsGet("rr_last_name", "")) + "\"></label>" +
          "<label class=\"field\">Custom amount (USD)<input id=\"customAmount\" type=\"number\" min=\"1\" max=\"5000\" step=\"1\" placeholder=\"or enter your own\" value=\"" + (m.customAmount > 0 ? esc(m.customAmount) : "") + "\"></label>" +
          "<label class=\"field field-wide\">Message (optional)<textarea id=\"donorMessage\" name=\"message\" rows=\"2\" maxlength=\"240\" placeholder=\"Send a little encouragement.\"></textarea></label>" +
          "<button class=\"primary-btn donation-submit\" id=\"donateBtn\" type=\"submit\">Complete simulated gift</button>" +
        "</form>" +
        "<p class=\"demo-banner\">No card, no charge. This checkout only writes to the local demo ledger.</p>" +
      "</div>" +
      "<div class=\"modal-section\">" +
        "<h4>Send a free signal</h4>" +
        "<p class=\"section-hint\">Share this relay to unlock a " + money(state.impact ? state.impact.match_per_action : 0.25, 2) + " sponsor match. Sponsor pool left: " + money(state.impact ? state.impact.sponsor_remaining : 0, 2) + ". Daily and session caps apply.</p>" +
        "<div class=\"action-row\">" +
          "<button class=\"share-btn\" id=\"shareBtn\" type=\"button\">Share &amp; unlock " + money(state.impact ? state.impact.match_per_action : 0.25, 2) + "</button>" +
          "<span class=\"action-status\" id=\"actionStatus\"></span>" +
        "</div>" +
      "</div>" +
      "<div class=\"modal-foot\">Rescue Relay is an independent demo for the PetFinder.my AI Fur Good challenge. Adoption appeal is a screening signal, not a promise of adoption; ask and abuse results are simulated. No external AI API is called.</div>";
    $("#modalContent").innerHTML = html;
    updateDonateLabel();
  }

  function effectiveAmount() {
    if (!state.modal) return 0;
    if (Number(state.modal.customAmount) > 0) return Number(state.modal.customAmount);
    return Number(state.modal.selectedAsk) || 0;
  }

  function updateDonateLabel() {
    var btn = $("#donateBtn");
    if (!btn) return;
    var amount = effectiveAmount();
    btn.textContent = amount > 0 ? "Complete simulated gift of " + money(amount, 2) : "Choose an amount";
  }

  function selectAsk(amount) {
    if (!state.modal) return;
    state.modal.selectedAsk = amount;
    state.modal.customAmount = 0;
    $$(".ask-option").forEach(function (btn) { btn.classList.toggle("is-selected", Number(btn.getAttribute("data-ask")) === Number(amount)); });
    var custom = $("#customAmount");
    if (custom) custom.value = "";
    updateDonateLabel();
  }

  async function submitDonation(form) {
    if (!state.modal || state.modal.busy) return;
    var amount = effectiveAmount();
    if (!(amount > 0)) { toast("Choose or enter a gift amount first.", true); return; }
    var donorName = ($("#donorName") && $("#donorName").value || "").trim() || "Anonymous friend";
    var message = ($("#donorMessage") && $("#donorMessage").value || "").trim();
    state.modal.busy = true;
    try {
      var data = await api("/api/donations", {
        method: "POST",
        body: JSON.stringify({ campaign_id: state.modal.campaignId, amount_usd: amount, donor_name: donorName, message: message })
      });
      var donor = donorInfo();
      lsSet("rr_donor_count", donor.count + 1);
      lsSet("rr_donor_total", donor.total + amount);
      lsSet("rr_last_donation", Date.now());
      lsSet("rr_last_name", donorName);
      state.modal.receipt = amount;
      state.modal.campaign = data.campaign;
      state.modal.customAmount = 0;
      await reloadAsks();
      var rec = (state.modal.asks.suggestions || []).filter(function (s) { return s.recommended; })[0] || (state.modal.asks.suggestions || [])[0];
      state.modal.selectedAsk = rec ? rec.ask : state.modal.selectedAsk;
      await refreshData();
      renderModal();
      toast("Simulated gift recorded — thank you!");
    } catch (err) {
      toast("Could not record the gift: " + err.message, true);
    } finally {
      state.modal.busy = false;
    }
  }

  function todayKey() {
    var d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  function actionHistory() {
    try {
      var raw = lsGet("rr_action_history", "{}");
      var parsed = JSON.parse(raw);
      if (parsed.date === todayKey()) return parsed;
    } catch (err) { /* ignore */ }
    return { date: todayKey(), count: 0, last: 0 };
  }

  function sessionId() {
    var existing = lsGet("rr_session", "");
    if (existing) return existing;
    var created = "";
    try { created = (window.crypto && window.crypto.randomUUID) ? window.crypto.randomUUID() : ""; } catch (err) { created = ""; }
    if (!created) created = "s-" + Math.random().toString(36).slice(2) + "-" + Date.now().toString(36);
    lsSet("rr_session", created);
    return created;
  }

  async function copyText(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (err) { /* fall through */ }
    try {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(area);
      return ok;
    } catch (err) { return false; }
  }

  async function doShare() {
    if (!state.modal || state.modal.busy) return;
    var m = state.modal;
    var button = $("#shareBtn");
    var status = $("#actionStatus");
    if (button) button.disabled = true;
    if (status) { status.textContent = "Checking…"; status.classList.remove("blocked"); }
    var link = window.location.origin + window.location.pathname + "#pet=" + encodeURIComponent(m.campaignId);
    var copied = await copyText(link);
    var history = actionHistory();
    var donor = donorInfo();
    var payload = {
      campaign_id: m.campaignId,
      session_id: sessionId(),
      action_type: "share",
      dwell_ms: Math.min(3600000, Math.max(0, Math.round(performance.now()))),
      actions_last_24h: history.count,
      seconds_since_last_action: history.last ? Math.max(0, (Date.now() - history.last) / 1000) : 3600,
      copy_succeeded: copied ? 1 : 0,
      new_visitor: (donor.count === 0 && history.count === 0) ? 1 : 0,
      is_webdriver: navigator.webdriver ? 1 : 0
    };
    try {
      var data = await api("/api/actions", { method: "POST", body: JSON.stringify(payload) });
      if (data.accepted) {
        lsSet("rr_action_history", JSON.stringify({ date: todayKey(), count: history.count + 1, last: Date.now() }));
        if (status) { status.textContent = "Verified — " + money(data.sponsor_amount, 2) + " unlocked"; status.classList.remove("blocked"); }
        if (button) button.disabled = false;
        state.modal.campaign = data.campaign;
        state.modal.receipt = null;
        await refreshData();
        m.campaign = data.campaign;
        await reloadAsks();
        renderModal();
        if (copied) toast("Link copied and " + money(data.sponsor_amount, 2) + " sponsor match unlocked.");
        else toast("Signal verified and " + money(data.sponsor_amount, 2) + " unlocked. Link copy failed — copy it from the address bar.");
      } else {
        var reasons = {
          abuse_filter: "This signal could not be verified, so the sponsor match was not used.",
          daily_limit: "You've reached today's verified-action limit for this browser. Come back tomorrow.",
          sponsor_budget_exhausted: "The demo sponsor pool is fully matched for now."
        };
        if (status) { status.textContent = "Not counted"; status.classList.add("blocked"); }
        if (button) button.disabled = false;
        toast(reasons[data.reason] || "This signal was not counted.", true);
      }
    } catch (err) {
      if (status) { status.textContent = "Not counted"; status.classList.add("blocked"); }
      if (button) button.disabled = false;
      toast("Could not record the signal: " + err.message, true);
    }
  }

  function resultHtml(campaign) {
    var drivers = (campaign.drivers || []).map(function (d) {
      var negative = d.direction === "lowers";
      return "<li><span>" + esc(d.label) + "</span><b class=\"" + (negative ? "lower" : "") + "\">" +
        (negative ? "−" : "+") + esc(Math.abs(Number(d.contribution) || 0).toFixed(2)) + "</b></li>";
    }).join("");
    return "<span class=\"result-label\">Relay created</span>" +
      "<div class=\"result-score-row\"><span class=\"result-score\">" + esc(Number(campaign.appeal_pct || 0).toFixed(0)) + "<small>%</small></span>" +
      "<span class=\"result-label\">estimated 30-day adoption appeal</span></div>" +
      "<div class=\"badge-row\"><span class=\"pill " + priorityClass(campaign.priority_label) + "\">" + esc(campaign.priority_label) + "</span>" +
      "<span class=\"ledger-tag\">goal " + money(campaign.goal_usd, 0) + " · " + esc(campaign.purpose) + "</span></div>" +
      "<p class=\"section-note\" style=\"margin:14px 0 0;font-size:.78rem\">What is shaping the score?</p>" +
      "<ul class=\"driver-list\">" + drivers + "</ul>" +
      "<div class=\"preview-story\">" + esc(campaign.story) + "</div>" +
      "<div class=\"result-actions\"><button class=\"primary-btn\" data-open=\"" + esc(campaign.id) + "\" type=\"button\">Open the donor page <span aria-hidden=\"true\">→</span></button>" +
      "<button class=\"secondary-btn\" id=\"anotherRelay\" type=\"button\">Start another</button></div>";
  }

  async function submitRelay(event) {
    event.preventDefault();
    var formEl = event.currentTarget;
    var form = new FormData(formEl);
    var num = function (key, fallback) {
      var v = Number(form.get(key));
      return Number.isFinite(v) ? v : fallback;
    };
    var payload = {
      name: String(form.get("name") || "").trim(),
      pet_type: String(form.get("pet_type") || "dog"),
      breed_id: num("breed_id", 307),
      age_months: num("age_months", 24),
      gender: String(form.get("gender") || "mixed"),
      health: String(form.get("health") || "healthy"),
      vaccinated: String(form.get("vaccinated") || "not_sure"),
      dewormed: String(form.get("dewormed") || "not_sure"),
      sterilized: String(form.get("sterilized") || "not_sure"),
      fee: num("fee", 0),
      photos: num("photos", 3),
      videos: num("videos", 0),
      state_id: num("state_id", 41326),
      maturity_size: String(form.get("maturity_size") || "medium"),
      fur_length: String(form.get("fur_length") || "short"),
      quantity: Math.max(1, num("quantity", 1)),
      description: String(form.get("description") || "").trim(),
      goal_usd: Math.max(25, num("goal_usd", 350)),
      purpose: String(form.get("purpose") || "urgent vet care"),
      organization: String(form.get("organization") || "Local rescue partner")
    };
    if (!payload.name) { toast("Give this pet a name first.", true); return; }
    var btn = formEl.querySelector("button[type=submit]");
    if (btn) { btn.disabled = true; btn.textContent = "Scoring…"; }
    try {
      var data = await api("/api/campaigns", { method: "POST", body: JSON.stringify(payload) });
      $("#createResult").innerHTML = resultHtml(data.campaign);
      await refreshData();
      toast("Relay created. The donor page is ready.");
      var result = $("#createResult");
      if (result && result.scrollIntoView) result.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (err) {
      toast("Could not create the relay: " + err.message, true);
    } finally {
      if (btn) { btn.disabled = false; btn.innerHTML = "Score this pet &amp; create relay <span aria-hidden=\"true\">→</span>"; }
    }
  }

  function setActionsBusy() {
    var button = $("#shareBtn");
    if (button) button.disabled = true;
  }

  function modalClick(event) {
    var ask = event.target.closest(".ask-option");
    if (ask) { selectAsk(Number(ask.getAttribute("data-ask"))); return; }
    if (event.target.closest("#shareBtn")) { doShare(); return; }
  }

  function modalSubmit(event) {
    if (event.target && event.target.id === "donationForm") {
      event.preventDefault();
      submitDonation(event.target);
    }
  }

  function modalInput(event) {
    if (event.target && event.target.id === "customAmount") {
      var value = Number(event.target.value) || 0;
      if (!state.modal) return;
      state.modal.customAmount = value;
      if (value > 0) {
        $$(".ask-option").forEach(function (btn) { btn.classList.remove("is-selected"); });
      }
      updateDonateLabel();
    }
  }

  async function modalChange(event) {
    if (event.target && event.target.id === "prefSelect") {
      lsSet("rr_pref", event.target.value || "");
      if (!state.modal) return;
      try {
        await reloadAsks();
        var rec = (state.modal.asks.suggestions || []).filter(function (s) { return s.recommended; })[0] || (state.modal.asks.suggestions || [])[0];
        state.modal.selectedAsk = rec ? rec.ask : state.modal.selectedAsk;
        state.modal.customAmount = 0;
        renderModal();
        var prefEl = $("#prefSelect");
        if (prefEl) prefEl.value = event.target.value || "";
      } catch (err) { toast("Could not refresh suggestions.", true); }
    }
  }

  function setupListeners() {
    document.addEventListener("click", function (event) {
      var filterBtn = event.target.closest(".filter-btn");
      if (filterBtn) { filterPets(filterBtn.getAttribute("data-filter")); return; }
      var openBtn = event.target.closest("[data-open]");
      if (openBtn) { event.preventDefault(); openModal(openBtn.getAttribute("data-open")); return; }
      if (event.target.closest("#fillSample")) { fillSample(); return; }
      if (event.target.closest("#anotherRelay")) { $("#createResult").innerHTML = "<div class=\"result-placeholder\"><div class=\"result-orbit\" aria-hidden=\"true\">🐕</div><h3>Ready for the next relay.</h3><p>Edit the profile above or try the sample again.</p></div>"; return; }
    });
    var modal = $("#modal");
    if (modal) {
      modal.addEventListener("click", function (event) { if (event.target === modal) closeModal(); });
    }
    var close = $("#closeModal");
    if (close) close.addEventListener("click", closeModal);
    document.addEventListener("keydown", function (event) { if (event.key === "Escape" && state.modal) closeModal(); });
    var form = $("#relayForm");
    if (form) form.addEventListener("submit", submitRelay);
    var petType = $("#petType");
    if (petType) petType.addEventListener("change", function () { fillBreeds(); });
    var reset = $("#resetDemo");
    if (reset) reset.addEventListener("click", async function () {
      try {
        await api("/api/reset", { method: "POST", body: "{}" });
        if (state.modal) closeModal();
        await refreshData();
        toast("Demo data restored.");
      } catch (err) { toast("Could not reset: " + err.message, true); }
    });
    var modalContent = $("#modalContent");
    if (modalContent) {
      modalContent.addEventListener("click", modalClick);
      modalContent.addEventListener("submit", modalSubmit);
      modalContent.addEventListener("input", modalInput);
      modalContent.addEventListener("change", modalChange);
    }
    window.addEventListener("hashchange", function () {
      var match = window.location.hash.match(/^#pet=(.+)$/);
      if (match && (!state.modal || state.modal.campaignId !== decodeURIComponent(match[1]))) {
        openModal(decodeURIComponent(match[1]));
      }
    });
  }

  async function init() {
    try {
      var results = await Promise.all([api("/api/form-options"), api("/api/pets"), api("/api/impact")]);
      state.options = results[0];
      state.campaigns = results[1].campaigns || [];
      state.impact = results[2];
      setupSelects();
      setupListeners();
      renderOwnerLinks();
      renderAll();
      var match = window.location.hash.match(/^#pet=(.+)$/);
      if (match) openModal(decodeURIComponent(match[1]));
    } catch (err) {
      toast("Could not load the demo: " + err.message, true);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
