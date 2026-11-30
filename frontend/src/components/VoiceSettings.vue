<template>
  <div class="voice-settings">
    <label class="vs-row">
      <span>Assistant language</span>
      <select :value="language" @change="$emit('update:language', $event.target.value)">
        <option value="en">English</option>
        <option value="te">Telugu</option>
        <option value="hi">Hindi</option>
      </select>
    </label>
    <label class="vs-row vs-check">
      <input type="checkbox" :checked="speak" @change="$emit('update:speak', $event.target.checked)" />
      <span>Spoken replies</span>
    </label>
  </div>
</template>

<script setup>
defineProps({
  language: { type: String, default: 'en' },
  speak: { type: Boolean, default: true },
})
defineEmits(['update:language', 'update:speak'])
</script>

<style scoped>
.voice-settings { display: flex; flex-direction: column; gap: 0.5rem; padding: 0.5rem 0; font-size: 0.8rem; }
.vs-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
.vs-check { justify-content: flex-start; }
.vs-row select { padding: 0.25rem 0.4rem; border-radius: 8px; border: 1px solid var(--border-light, #e2e8f0); }
</style>
