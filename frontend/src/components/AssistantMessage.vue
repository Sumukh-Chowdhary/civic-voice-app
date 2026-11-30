<template>
  <div class="asst-msg" :class="role">
    <div class="asst-bubble">
      <div class="asst-text">{{ text }}</div>
      <div v-if="sources && sources.length" class="asst-sources">
        <span class="asst-src-label">Based on:</span>
        <span v-for="(s, i) in sources.slice(0, 3)" :key="i" class="asst-src">{{ s.title }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  text: { type: String, default: '' },
  role: { type: String, default: 'bot' }, // 'bot' | 'user'
  sources: { type: Array, default: () => [] },
})
</script>

<style scoped>
.asst-msg { display: flex; margin: 0.35rem 0; }
.asst-msg.user { justify-content: flex-end; }
.asst-bubble { max-width: 88%; padding: 0.55rem 0.75rem; border-radius: 14px; font-size: 0.86rem; line-height: 1.4; }
.asst-msg.bot .asst-bubble { background: var(--bg-page, #f1f5f9); color: var(--text-primary, #1e293b); border: 1px solid var(--border-light, #e2e8f0); }
.asst-msg.user .asst-bubble { background: var(--primary, #2563eb); color: #fff; }
.asst-sources { margin-top: 0.4rem; font-size: 0.7rem; color: var(--text-muted, #64748b); display: flex; flex-wrap: wrap; gap: 0.3rem; }
.asst-src { background: #fff; border: 1px solid var(--border-light, #e2e8f0); border-radius: 999px; padding: 0.05rem 0.4rem; }
</style>
