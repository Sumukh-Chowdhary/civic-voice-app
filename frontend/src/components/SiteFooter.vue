<template>
  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-brand">
        <div class="footer-logo">CivicVoice</div>
        <p class="footer-desc">
          {{ t(displayLang, 'footerDesc') }}
        </p>
      </div>

      <div class="footer-cols">
        <div class="footer-col">
          <h4>{{ t(displayLang, 'footerPlatform') }}</h4>
          <button type="button" class="footer-link" @click="$emit('navigate', user ? 'home' : 'landing')">
            {{ t(displayLang, 'navHome') }}
          </button>
          <button v-if="user" type="button" class="footer-link" @click="$emit('navigate', 'my-complaints')">
            {{ t(displayLang, 'navMyComplaints') }}
          </button>
          <button v-if="user" type="button" class="footer-link" @click="$emit('navigate', 'all-complaints')">
            {{ t(displayLang, 'navAllActive') }}
          </button>
          <button v-if="!user" type="button" class="footer-link" @click="$emit('navigate', 'login')">Citizen Login</button>
          <button v-if="!user" type="button" class="footer-link" @click="$emit('navigate', 'register')">Create Account</button>
        </div>

        <div class="footer-col">
          <h4>{{ t(displayLang, 'footerLangs') }}</h4>
          <span class="footer-item">తెలుగు (Telugu)</span>
          <span class="footer-item">English &amp; Tenglish</span>
        </div>
      </div>
    </div>

    <div class="footer-bottom">
      <span>{{ t(displayLang, 'footerBottomLeft') }}</span>
      <span>{{ t(displayLang, 'footerBottomRight') }}</span>
    </div>
  </footer>
</template>

<script setup>
import { t } from '../i18n'

defineProps({
  user: { type: Object, default: null },
  displayLang: { type: String, default: 'en' },
})
defineEmits(['navigate'])
</script>

<style scoped>
.site-footer {
  background: var(--bg-surface);
  border-top: 1px solid var(--border-light);
  margin-top: auto;
}

.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem 1.25rem 1.5rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 2rem;
}

.footer-brand {
  max-width: 360px;
}

.footer-logo {
  font-size: 1.05rem;
  font-weight: 800;
  color: var(--text-primary);
  margin-bottom: 0.45rem;
}

.footer-desc {
  font-size: 0.85rem;
  color: var(--text-muted);
  line-height: 1.55;
}

.footer-cols {
  display: flex;
  flex-wrap: wrap;
  gap: 2.5rem;
}

.footer-col {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.footer-col h4 {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-primary);
  margin-bottom: 0.25rem;
}

.footer-link {
  background: none;
  border: none;
  padding: 0;
  text-align: left;
  font-size: 0.85rem;
  color: var(--text-secondary);
  cursor: pointer;
}

.footer-link:hover {
  color: var(--primary);
}

.footer-item {
  font-size: 0.85rem;
  color: var(--text-muted);
}

.footer-bottom {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem 1.25rem;
  border-top: 1px solid var(--border-light);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.78rem;
  color: var(--text-muted);
}
</style>
