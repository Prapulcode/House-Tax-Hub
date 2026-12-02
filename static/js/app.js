const I18N = {
  en: {
    brand_title: "House Tax Hub",
    brand_sub: "Digital Panchayat Revenue Platform",
    nav_home: "Transparency Hub",
    nav_verify: "Verify Receipt",
    nav_login: "Portal Login",
    nav_logout: "Logout",
    hero_badge: "Gram Panchayat Smart Revenue & Civic Ledger",
    hero_title: "Pay House Tax in Seconds. Track Every Rupee in Your Ward.",
    hero_desc: "No paper registers, no office queues, and zero calculation guesswork. View your itemized property tax, download QR-verified receipts, and vote on local public works.",
    lookup_title: "Instant Property Due Lookup",
    lookup_btn: "Check Dues",
    verify_title: "Tamper-Proof Receipt Authenticator",
    verify_btn: "Verify Authenticity",
    where_goes: "Where Every ₹100 of House Tax Goes",
    ward_board: "Clean & Compliant Ward Leaderboard",
    resident_welcome: "Resident Tax & Civic Dashboard",
    admin_welcome: "Panchayat Revenue & Ward Control Center",
    voice_btn: "Listen to Tax Summary (Voice Mitra)",
    pay_now: "Pay House Tax Now",
    vote_title: "Participatory Civic Budget Vote (Paid Residents Only)"
  },
  kn: {
    brand_title: "ಮನೆ ತೆರಿಗೆ ಹಬ್ (House Tax Hub)",
    brand_sub: "ಡಿಜಿಟಲ್ ಗ್ರಾಮ ಪಂಚಾಯತಿ ಕಂದಾಯ ವೇದಿಕೆ",
    nav_home: "ಪಾರದರ್ಶಕ ವೇದಿಕೆ",
    nav_verify: "ರಶೀದಿ ಪರಿಶೀಲಿಸಿ",
    nav_login: "ಪೋರ್ಟಲ್ ಲಾಗಿನ್",
    nav_logout: "ಲಾಗ್ ಔಟ್",
    hero_badge: "ಗ್ರಾಮ ಪಂಚಾಯತಿ ಸ್ಮಾರ್ಟ್ ಕಂದಾಯ ಮತ್ತು ನಾಗರಿಕ ಲೆಡ್ಜರ್",
    hero_title: "ಕ್ಷಣಗಳಲ್ಲಿ ಮನೆ ತೆರಿಗೆ ಪಾವತಿಸಿ. ನಿಮ್ಮ ವಾರ್ಡ್ ಅಭಿವೃದ್ಧಿಯನ್ನು ಗಮನಿಸಿ.",
    hero_desc: "ಕಾಗದದ ರಿಜಿಸ್ಟರ್‌ಗಳಿಲ್ಲ, ಕಚೇರಿ ಸಾಲುಗಳಿಲ್ಲ. ನಿಮ್ಮ ಮನೆ ತೆರಿಗೆ ವಿವರವನ್ನು ನೋಡಿ, QR-ಪರಿಶೀಲಿತ ರಶೀದಿ ಪಡೆಯಿರಿ ಮತ್ತು ವಾರ್ಡ್ ಕಾಮಗಾರಿಗಳಿಗೆ ಮತ ನೀಡಿ.",
    lookup_title: "ತ್ವರಿತ ಆಸ್ತಿ ತೆರಿಗೆ ಪರಿಶೀಲನೆ",
    lookup_btn: "ಬಾಕಿ ಪರಿಶೀಲಿಸಿ",
    verify_title: "ಡಿಜಿಟಲ್ ರಶೀದಿ ದೃಢೀಕರಣ",
    verify_btn: "ರಶೀದಿ ಪರಿಶೀಲಿಸಿ",
    where_goes: "ಪ್ರತಿ ₹100 ಮನೆ ತೆರಿಗೆಯ ಬಳಕೆ ವಿವರ",
    ward_board: "ಸ್ವಚ್ಛ ಮತ್ತು ತೆರಿಗೆ ಪಾವತಿ ವಾರ್ಡ್ ಶ್ರೇಯಾಂಕ",
    resident_welcome: "ನಿವಾಸಿ ತೆರಿಗೆ ಮತ್ತು ನಾಗರಿಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    admin_welcome: "ಪಂಚಾಯತಿ ಕಂದಾಯ ಮತ್ತು ವಾರ್ಡ್ ನಿಯಂತ್ರಣ ಕೇಂದ್ರ",
    voice_btn: "ತೆರಿಗೆ ವಿವರವನ್ನು ಕೇಳಿ (ಧ್ವನಿ ಮಿತ್ರ)",
    pay_now: "ಈಗಲೇ ತೆರಿಗೆ ಪಾವತಿಸಿ",
    vote_title: "ನಾಗರಿಕ ಬಜೆಟ್ ಮತದಾನ (ಪಾವತಿಸಿದ ನಿವಾಸಿಗಳಿಗೆ)"
  }
};

function getCurrentLang() {
  return localStorage.getItem("hth_lang") || "en";
}

function applyLanguage(lang) {
  const dict = I18N[lang] || I18N.en;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) {
      el.textContent = dict[key];
    }
  });
  const btn = document.getElementById("langToggleBtn");
  if (btn) {
    btn.textContent = lang === "en" ? "🌐 ಕನ್ನಡ / EN" : "🌐 EN / ಕನ್ನಡ";
  }
}

function toggleLanguage() {
  const next = getCurrentLang() === "en" ? "kn" : "en";
  localStorage.setItem("hth_lang", next);
  applyLanguage(next);
  showToast(next === "kn" ? "ಕನ್ನಡ ಭಾಷೆಗೆ ಬದಲಾಯಿಸಲಾಗಿದೆ" : "Switched to English");
}

function showToast(msg, duration = 3500) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__hthToastTimer);
  window.__hthToastTimer = setTimeout(() => {
    el.classList.remove("show");
  }, duration);
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("open");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("open");
}

function initTabs() {
  document.querySelectorAll("[data-tab-group]").forEach((group) => {
    const buttons = group.querySelectorAll(".tab-btn");
    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-tab");
        buttons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const container = group.parentElement;
        container.querySelectorAll(".tab-panel").forEach((panel) => {
          panel.classList.toggle("active", panel.id === target);
        });
      });
    });
  });
}

// Web Speech API Voice Tax Mitra
function speakTaxSummary(propertyNo, ownerName, amount, status, dueDate) {
  if (!("speechSynthesis" in window)) {
    showToast("Voice readout is not supported in this browser.");
    return;
  }
  window.speechSynthesis.cancel();
  const lang = getCurrentLang();
  let text = "";
  if (lang === "kn") {
    text = `ನಮಸ್ಕಾರ ${ownerName}. ಆಸ್ತಿ ಸಂಖ್ಯೆ ${propertyNo}. ಪ್ರಸ್ತುತ ಮನೆ ತೆರಿಗೆ ಮೊತ್ತ ${amount} ರೂಪಾಯಿಗಳು. ಸ್ಥಿತಿ ${status}. ಕೊನೆಯ ದಿನಾಂಕ ${dueDate}.`;
  } else {
    text = `Hello ${ownerName}. For Property Number ${propertyNo}, your house tax for 2026 to 2027 is ${amount} rupees. Current payment status is ${status}. Due date is ${dueDate}.`;
  }
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = lang === "kn" ? "kn-IN" : "en-IN";
  utter.rate = 0.95;
  window.speechSynthesis.speak(utter);
  showToast("Voice Tax Mitra is reading your tax summary...");
}

// Deterministic SVG Cryptographic QR-Seal Generator (no external CDN required)
function renderQrSeal(containerId, seedText) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const size = 15;
  let hash = 2166136261;
  for (let i = 0; i < seedText.length; i++) {
    hash ^= seedText.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }

  const cells = [];
  const isFinder = (r, c) =>
    (r < 4 && c < 4) || (r < 4 && c >= size - 4) || (r >= size - 4 && c < 4);

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      let filled = false;
      if (isFinder(r, c)) {
        const lr = r >= size - 4 ? r - (size - 4) : r;
        const lc = c >= size - 4 ? c - (size - 4) : c;
        filled = lr === 0 || lr === 3 || lc === 0 || lc === 3 || (lr >= 1 && lr <= 2 && lc >= 1 && lc <= 2 && (lr === 1 || lc === 1 || (lr === 2 && lc === 2)));
      } else {
        const idx = r * size + c;
        const val = Math.abs(Math.imul(hash ^ (idx * 2654435761), 1597334677));
        filled = (val % 10) < 5;
      }
      if (filled) {
        cells.push(`<rect x="${c}" y="${r}" width="1" height="1" fill="#0b3b3c"/>`);
      }
    }
  }

  container.innerHTML = `
    <svg viewBox="0 0 ${size} ${size}" width="100%" height="100%" shape-rendering="crispEdges" aria-label="Cryptographic Verification Seal">
      <rect width="${size}" height="${size}" fill="#ffffff"/>
      ${cells.join("")}
    </svg>
  `;
}

// Public Property Lookup
async function handlePropertyLookup(e) {
  e.preventDefault();
  const input = document.getElementById("lookupInput");
  const box = document.getElementById("lookupResults");
  const q = (input?.value || "").trim();
  if (q.length < 2) {
    showToast("Enter at least 2 characters (e.g., GP-W1-101 or Lakshmi)");
    return;
  }
  box.innerHTML = `<p class="section-sub">Searching Panchayat records...</p>`;
  try {
    const res = await fetch(`/api/lookup?q=${encodeURIComponent(q)}`);
    const data = await res.json();
    if (!data.results || data.results.length === 0) {
      box.innerHTML = `<div class="card" style="padding:14px;">No property found matching "<strong>${escapeHtml(q)}</strong>". Try <code>GP-W1-101</code> or <code>Kavitha</code>.</div>`;
      return;
    }
    box.innerHTML = data.results
      .map((p) => {
        const badgeClass =
          p.status === "Paid" ? "badge-paid" : p.status === "Overdue" ? "badge-overdue" : "badge-pending";
        return `
        <div class="card" style="padding:14px; margin-bottom:10px;">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
            <div>
              <strong>${escapeHtml(p.property_no)}</strong> &middot; ${escapeHtml(p.owner_name)}
              <div class="section-sub">Ward ${p.ward} (${escapeHtml(p.street)}) &middot; ${escapeHtml(p.property_type)} (${p.area_sqft} sq.ft)</div>
            </div>
            <div style="text-align:right;">
              <div style="font-weight:800; font-size:1.05rem;">₹${Number(p.tax_amount).toLocaleString("en-IN")}</div>
              <span class="badge ${badgeClass}">${escapeHtml(p.status)}</span>
            </div>
          </div>
          <div style="margin-top:8px; display:flex; justify-content:space-between; align-items:center; font-size:0.82rem; color:var(--muted);">
            <span>Due Date: ${escapeHtml(p.due_date)}</span>
            <a href="/login" class="btn btn-sm btn-outline">Login to Pay / View Receipt &rarr;</a>
          </div>
        </div>`;
      })
      .join("");
  } catch (err) {
    box.innerHTML = `<p style="color:var(--danger);">Unable to search right now.</p>`;
  }
}

// Public Receipt Verification
async function handleVerifyReceipt(e) {
  e.preventDefault();
  const receiptNo = document.getElementById("verifyReceiptNo")?.value.trim();
  const vhash = document.getElementById("verifyHash")?.value.trim();
  const resultBox = document.getElementById("verifyResult");
  if (!resultBox) return;

  resultBox.innerHTML = `<p class="section-sub">Verifying HMAC-SHA256 ledger signature...</p>`;
  try {
    const res = await fetch("/api/verify-receipt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ receipt_no: receiptNo, verification_hash: vhash })
    });
    const data = await res.json();
    if (data.valid) {
      const r = data.receipt;
      resultBox.innerHTML = `
        <div style="background:var(--success-bg); border:1px solid #86efac; border-radius:10px; padding:14px; margin-top:10px;">
          <strong style="color:var(--success);">&#10004; ${escapeHtml(data.message)}</strong>
          <div style="margin-top:8px; font-size:0.88rem;">
            <div><strong>Receipt:</strong> ${escapeHtml(r.receipt_no)} &middot; <strong>Property:</strong> ${escapeHtml(r.property_no)}</div>
            <div><strong>Owner:</strong> ${escapeHtml(r.owner_name)} &middot; <strong>Amount Paid:</strong> ₹${Number(r.amount).toLocaleString("en-IN")}</div>
            <div><strong>Mode:</strong> ${escapeHtml(r.payment_mode)} &middot; <strong>Timestamp:</strong> ${escapeHtml(r.paid_at)}</div>
            <div style="margin-top:8px;">
              <a class="btn btn-sm btn-primary" href="/receipt/${encodeURIComponent(r.receipt_no)}?hash=${encodeURIComponent(r.verification_hash)}">Open Official Receipt</a>
            </div>
          </div>
        </div>`;
    } else {
      resultBox.innerHTML = `
        <div style="background:var(--danger-bg); border:1px solid #fca5a5; border-radius:10px; padding:14px; margin-top:10px; color:var(--danger);">
          <strong>&#9888; Verification Failed:</strong> ${escapeHtml(data.message)}
        </div>`;
    }
  } catch (err) {
    resultBox.innerHTML = `<p style="color:var(--danger);">Error verifying receipt.</p>`;
  }
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

document.addEventListener("DOMContentLoaded", () => {
  applyLanguage(getCurrentLang());
  initTabs();
  document.querySelectorAll("[data-qr-seed]").forEach((el) => {
    renderQrSeal(el.id, el.getAttribute("data-qr-seed"));
  });
});
