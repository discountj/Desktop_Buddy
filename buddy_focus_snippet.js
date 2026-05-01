/**
 * Focus Integration for index.html
 * Paste this into your <script> block in index.html.
 * It fetches from the /focus endpoint added by buddy_focus_integration.py
 * and updates Buddy's face emotion and nudge message automatically.
 */

// ── Config ───────────────────────────────────────────────────────────────────
const FOCUS_POLL_MS = 5 * 60 * 1000; // poll every 5 minutes
let focusData = null;

// ── Fetch from Flask /focus endpoint ─────────────────────────────────────────
async function fetchFocusData() {
  try {
    const res = await fetch('/focus');
    if (!res.ok) throw new Error(res.status);
    focusData = await res.json();
    applyFocusToUI(focusData);
    console.log('[Focus] Updated:', focusData.energyState);
  } catch (e) {
    console.warn('[Focus] Could not fetch:', e.message);
  }
}

// ── Apply Focus data to Buddy's UI ───────────────────────────────────────────
function applyFocusToUI(data) {
  if (!data) return;

  // 1. Set Buddy's face emotion based on energy state
  //    Change the string values to match your actual mood names in index.html
  if (typeof setMood === 'function') {
    setMood(data.buddyEmotion || 'idle');
  }

  // 2. Show nudge message in the chat or a status bar
  if (data.nudge) {
    const nudgeEl = document.getElementById('focus-nudge');
    if (nudgeEl) nudgeEl.textContent = data.nudge;
  }

  // 3. Update peak hours indicator if you have one
  const peakEl = document.getElementById('focus-peak');
  if (peakEl) {
    peakEl.textContent = data.isPeakHours ? '⚡ ' + data.peakHours : data.peakHours;
    peakEl.style.color = data.isPeakHours ? '#2D5A27' : '#C17F3E';
  }

  // 4. Update session length display
  const sessionEl = document.getElementById('focus-session');
  if (sessionEl) sessionEl.textContent = data.sessionLength;
}

// ── Morning briefing — call this when alarm goes off ─────────────────────────
async function speakMorningBriefing() {
  try {
    const res = await fetch('/focus/briefing');
    const data = await res.json();
    if (data.briefing && typeof speak === 'function') {
      speak(data.briefing); // use your existing speak() function
    }
    // Also trigger happy/excited face during briefing
    if (typeof setMood === 'function') {
      setMood('excited');
      setTimeout(() => setMood('happy'), 3000);
    }
  } catch (e) {
    console.warn('[Focus] Briefing failed:', e.message);
  }
}

// ── Force refresh Focus data ──────────────────────────────────────────────────
async function refreshFocusData() {
  await fetch('/focus/refresh');
  await fetchFocusData();
}

// ── Add Focus status to Buddy's greeting ─────────────────────────────────────
// Call this inside your existing onBuddyReady() or window.onload
function initFocusIntegration() {
  // Fetch immediately on load
  fetchFocusData();

  // Poll every 5 minutes
  setInterval(fetchFocusData, FOCUS_POLL_MS);

  // If Buddy has a system prompt, append Focus context
  // Find where you build the system prompt and add:
  //   if (focusData) systemPrompt += buildFocusContext();
}

function buildFocusContext() {
  if (!focusData) return '';
  return `\n\nUSER SCHEDULE CONTEXT (from Focus app):
- Current energy state: ${focusData.energyState}
- Is peak hours right now: ${focusData.isPeakHours}
- Peak hours: ${focusData.peakHours}
- Session length: ${focusData.sessionLength}
- Personality type: ${focusData.personalityType}
- Nudge: ${focusData.nudge}
Use this to give personalized, schedule-aware responses. If it is peak hours, encourage focused work. If it is a relaxed period, suggest lighter tasks.`;
}

// ── Wire up voice commands ────────────────────────────────────────────────────
// In your existing voice/chat handler, add these keyword checks:
function handleFocusVoiceCommand(text) {
  const t = text.toLowerCase();

  if (t.includes('what are my peak hours') || t.includes('when should i study')) {
    if (focusData?.peakHours) {
      speak(`Your peak hours are ${focusData.peakHours}. ${focusData.nudge}`);
      return true;
    }
  }

  if (t.includes('morning briefing') || t.includes('what do i have today')) {
    speakMorningBriefing();
    return true;
  }

  if (t.includes('am i in peak') || t.includes('is it my peak')) {
    const msg = focusData?.isPeakHours
      ? `Yes! Right now is your peak time — ${focusData.peakHours}. Get the hard stuff done.`
      : `Not quite. Your peak hours are ${focusData?.peakHours || 'not set yet'}.`;
    speak(msg);
    return true;
  }

  if (t.includes('open focus') || t.includes('open my schedule')) {
    window.open('https://app-sigma-taupe.vercel.app/dashboard', '_blank');
    speak('Opening Focus for you.');
    return true;
  }

  return false; // not a Focus command, pass to Claude
}

// ── Init on page load ─────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', initFocusIntegration);
