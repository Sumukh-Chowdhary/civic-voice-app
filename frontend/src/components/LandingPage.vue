<template>
  <div class="landing">
    <!-- Crisp Light Hero Section -->
    <section class="hero">
      <div class="hero-inner">
        <div class="hero-copy">
          <div class="hero-kicker">
            <span class="kicker-badge">CIVICVOICE · VOICE-FIRST INDIA</span>
          </div>

          <h1 class="hero-title">
            India has a billion voices.<br />
            <span class="hero-accent">Speak for your city.</span>
          </h1>

          <p class="hero-subtitle">
            Report garbage accumulation, blocked drainage, damaged roads, broken streetlights, or water supply issues simply by speaking in Telugu, Hindi, English, or mixed speech — no long forms required.
          </p>

          <div class="hero-cta-row">
            <button type="button" class="btn-hero-primary" @click="$emit('navigate', 'register')">
              Get Started — Register →
            </button>
            <button type="button" class="btn-hero-secondary" @click="$emit('navigate', 'login')">
              Sign In to Account
            </button>
          </div>

          <div class="hero-stats">
            <div class="stat-item">
              <div>
                <div class="stat-label">LANGUAGES</div>
                <div class="stat-value">Telugu · Hindi · English · Mixed</div>
              </div>
            </div>
            <div class="stat-item">
              <div>
                <div class="stat-label">CIVIC CATEGORIES</div>
                <div class="stat-value">5 Core Urban Services</div>
              </div>
            </div>
            <div class="stat-item">
              <div>
                <div class="stat-label">TRACKING</div>
                <div class="stat-value">Instant Ticket &amp; Voice Status</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Light Multilingual Voice Showcase Card -->
        <div class="hero-visual" aria-hidden="true">
          <div class="voice-showcase">
            <div class="showcase-top-bar" />
            <div class="showcase-header">
              <span class="showcase-pill">● Live Voice Flow</span>
              <span class="showcase-lang">Auto-Detect</span>
            </div>

            <div class="showcase-pins">
              <div class="lang-card">
                <span class="lang-badge te">తెలుగు</span>
                <p>"మా కాలనీలో చెత్త 4 రోజులుగా తీయలేదు"</p>
              </div>
              <div class="lang-card">
                <span class="lang-badge hi">हिन्दी</span>
                <p>"हमारे रोड पर बहुत गड्ढे हैं चार दिन से"</p>
              </div>
              <div class="lang-card">
                <span class="lang-badge en">English / Tenglish</span>
                <p>"Streetlight not working near Ring Road"</p>
              </div>
            </div>

            <div class="showcase-result">
              <div class="result-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" y1="19" x2="12" y2="23" />
                  <line x1="8" y1="23" x2="16" y2="23" />
                </svg>
              </div>
              <div class="result-text">
                <strong>Guided Ticket Creation</strong>
                <span>Confirms issue → Location → Duration → CIV-2026-XXXX</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Middle Content: How It Works -->
    <section id="how-it-works" class="content-section">
      <div class="section-inner">
        <div class="section-head">
          <span class="section-eyebrow">SIMPLE 3-STEP FLOW</span>
          <h2 class="section-title">Designed for talking, not typing</h2>
          <p class="section-sub">
            CivicVoice guides you one question at a time and reads back your structured complaint before creating a ticket.
          </p>
        </div>

        <div class="steps-grid">
          <article class="info-card">
            <div class="card-step-num step-blue">01</div>
            <h3>Speak in Your Language</h3>
            <p>
              Tap the microphone and describe the issue naturally in Telugu, Hindi, English, Tenglish, or Hinglish.
            </p>
          </article>
          <article class="info-card">
            <div class="card-step-num step-violet">02</div>
            <h3>Guided Follow-Up</h3>
            <p>
              The assistant confirms the issue category and asks only for missing details — location, duration, and notes — one at a time.
            </p>
          </article>
          <article class="info-card">
            <div class="card-step-num step-emerald">03</div>
            <h3>Confirm &amp; Track Anytime</h3>
            <p>
              Review the spoken and visual summary, submit to receive a unique <code>CIV-2026-XXXX</code> ID, and check status by voice.
            </p>
          </article>
        </div>
      </div>
    </section>

    <!-- Middle Content: 5 Civic Categories -->
    <section id="categories" class="content-section alt-bg">
      <div class="section-inner">
        <div class="section-head">
          <span class="section-eyebrow">PUBLIC INFRASTRUCTURE &amp; CIVIC SERVICES</span>
          <h2 class="section-title">Everyday issues routed automatically</h2>
        </div>

        <div class="cat-grid">
          <div class="cat-card">
            <span class="cat-tag">01</span>
            <h4>Garbage Collection</h4>
            <p>Overflowing bins, uncollected waste, street littering → Sanitation Department</p>
          </div>
          <div class="cat-card">
            <span class="cat-tag">02</span>
            <h4>Blocked Drainage</h4>
            <p>Choked drains, sewage overflow, waterlogging → Stormwater &amp; Drainage Wing</p>
          </div>
          <div class="cat-card">
            <span class="cat-tag">03</span>
            <h4>Damaged Roads</h4>
            <p>Potholes, cracked roads, broken speed breakers → Roads &amp; Buildings Dept</p>
          </div>
          <div class="cat-card">
            <span class="cat-tag">04</span>
            <h4>Broken Streetlights</h4>
            <p>Non-working poles, flickering lamps, dark streets → Electrical &amp; Streetlight Wing</p>
          </div>
          <div class="cat-card">
            <span class="cat-tag">05</span>
            <h4>Water Supply</h4>
            <p>No water, pipeline leakage, low pressure → Municipal Water Works</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Middle Content: CTA Banner -->
    <section id="languages" class="content-section">
      <div class="section-inner">
        <div class="cta-banner">
          <div>
            <span class="section-eyebrow">CITIZEN ACCESS</span>
            <h2 class="cta-title">Ready to report an issue in your neighbourhood?</h2>
            <p class="cta-sub">
              Create your citizen account in seconds using your mobile number or email address.
            </p>
          </div>
          <div class="cta-actions">
            <button type="button" class="btn-cta-primary" @click="$emit('navigate', 'register')">
              Create Free Account →
            </button>
            <button type="button" class="btn-cta-secondary" @click="$emit('navigate', 'login')">
              Already registered? Login
            </button>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
defineEmits(['navigate'])
</script>

<style scoped>
.landing {
  display: flex;
  flex-direction: column;
}

/* Crisp Classy Multi-Color Light Hero */
.hero {
  background: linear-gradient(135deg, #eff6ff 0%, #f5f3ff 52%, #fefce8 100%);
  border-bottom: 1px solid var(--border-light);
  padding: 3.75rem 1.25rem 3.25rem;
}

.hero-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(300px, 0.85fr);
  gap: 2.5rem;
  align-items: center;
}

@media (max-width: 900px) {
  .hero-inner {
    grid-template-columns: 1fr;
  }
}

.hero-kicker {
  margin-bottom: 1rem;
}

.kicker-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--primary);
  background: #ffffff;
  border: 1px solid var(--primary-border);
  padding: 0.35rem 0.75rem;
  border-radius: var(--radius-full);
  box-shadow: var(--shadow-sm);
}

.hero-title {
  font-size: clamp(2.05rem, 4.2vw, 3.2rem);
  font-weight: 800;
  line-height: 1.14;
  letter-spacing: -0.025em;
  color: var(--text-primary);
  margin-bottom: 1rem;
}

.hero-accent {
  color: var(--primary);
  background: #dbeafe;
  padding: 0.04rem 0.45rem;
  border-radius: 10px;
  display: inline-block;
  margin-top: 0.18rem;
}

.hero-subtitle {
  font-size: 1.02rem;
  color: var(--text-secondary);
  max-width: 560px;
  margin-bottom: 1.75rem;
  line-height: 1.6;
}

.hero-cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.85rem;
  margin-bottom: 2.25rem;
}

.btn-hero-primary {
  min-height: 48px;
  padding: 0.7rem 1.45rem;
  border-radius: 11px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.95rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-hero-primary:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

.btn-hero-secondary {
  min-height: 48px;
  padding: 0.7rem 1.35rem;
  border-radius: 11px;
  border: 1px solid var(--border-medium);
  background: #ffffff;
  color: var(--text-primary);
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
}

.btn-hero-secondary:hover {
  background: var(--bg-muted);
}

.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 1.4rem 2.1rem;
  padding-top: 1.35rem;
  border-top: 1px solid var(--border-light);
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.stat-icon {
  font-size: 1.25rem;
}

.stat-label {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.stat-value {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-primary);
}

/* Light Voice Showcase Card */
.voice-showcase {
  position: relative;
  background: #ffffff;
  border: 1px solid var(--border-light);
  border-radius: 20px;
  padding: 1.35rem;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 0.95rem;
}

.showcase-top-bar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: var(--primary);
}

.showcase-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 0.2rem;
}

.showcase-pill {
  font-size: 0.74rem;
  font-weight: 700;
  color: var(--success);
  background: var(--success-soft);
  padding: 0.22rem 0.6rem;
  border-radius: var(--radius-full);
}

.showcase-lang {
  font-size: 0.74rem;
  font-weight: 700;
  color: var(--primary);
  background: var(--primary-soft);
  padding: 0.22rem 0.6rem;
  border-radius: var(--radius-full);
}

.showcase-pins {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.lang-card {
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
  padding: 0.7rem 0.85rem;
}

.lang-card p {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-top: 0.3rem;
}

.lang-badge {
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 0.14rem 0.5rem;
  border-radius: var(--radius-full);
}

.lang-badge.te {
  background: #e0f2fe;
  color: #0369a1;
}

.lang-badge.hi {
  background: #fef3c7;
  color: #b45309;
}

.lang-badge.en {
  background: #ede9fe;
  color: #6d28d9;
}

.showcase-result {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  border-radius: 12px;
  padding: 0.75rem 0.9rem;
}

.result-icon {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: var(--primary);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.15rem;
  flex-shrink: 0;
}

.result-text {
  display: flex;
  flex-direction: column;
}

.result-text strong {
  font-size: 0.86rem;
  color: var(--text-primary);
}

.result-text span {
  font-size: 0.76rem;
  color: var(--text-secondary);
}

/* Light Content Sections */
.content-section {
  padding: 3.25rem 1.25rem;
  background: var(--bg-page);
}

.content-section.alt-bg {
  background: var(--bg-surface);
  border-top: 1px solid var(--border-light);
  border-bottom: 1px solid var(--border-light);
}

.section-inner {
  max-width: 1200px;
  margin: 0 auto;
}

.section-head {
  max-width: 640px;
  margin-bottom: 2rem;
}

.section-eyebrow {
  display: inline-block;
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  color: var(--primary);
  margin-bottom: 0.45rem;
}

.section-title {
  font-size: 1.75rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
  margin-bottom: 0.5rem;
}

.section-sub {
  font-size: 0.96rem;
  color: var(--text-secondary);
}

.steps-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.15rem;
}

.info-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 1.4rem;
  box-shadow: var(--shadow-sm);
}

.card-step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 0.85rem;
  font-weight: 800;
  margin-bottom: 0.85rem;
}

.card-step-num.step-violet {
  background: var(--violet-soft);
  color: var(--violet);
}

.card-step-num.step-emerald {
  background: var(--success-soft);
  color: var(--success);
}

.info-card h3 {
  font-size: 1.05rem;
  font-weight: 700;
  margin-bottom: 0.4rem;
}

.info-card p {
  font-size: 0.9rem;
  color: var(--text-secondary);
}

.cat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 1rem;
}

.cat-card {
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  padding: 1.15rem;
}

.cat-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 0.78rem;
  font-weight: 700;
  margin-bottom: 0.6rem;
}

.cat-card h4 {
  font-size: 0.98rem;
  font-weight: 700;
  margin-bottom: 0.3rem;
}

.cat-card p {
  font-size: 0.84rem;
  color: var(--text-secondary);
}

.cta-banner {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-top: 4px solid var(--primary);
  border-radius: var(--radius-lg);
  padding: 2rem;
  box-shadow: var(--shadow-md);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1.5rem;
}

.cta-title {
  font-size: 1.4rem;
  font-weight: 800;
  color: var(--text-primary);
  margin-bottom: 0.35rem;
}

.cta-sub {
  font-size: 0.92rem;
  color: var(--text-secondary);
}

.cta-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.btn-cta-primary {
  min-height: 46px;
  padding: 0.65rem 1.35rem;
  border-radius: 10px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.92rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-cta-primary:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

.btn-cta-secondary {
  min-height: 46px;
  padding: 0.65rem 1.15rem;
  border-radius: 10px;
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-cta-secondary:hover {
  background: var(--bg-muted);
}
</style>
