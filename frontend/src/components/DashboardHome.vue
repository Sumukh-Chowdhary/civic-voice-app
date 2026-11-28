<template>
  <section class="dashboard">
    <div class="dash-header">
      <div class="dash-pills">
        <span class="pill-blue">• Citizen Portal</span>
        <span class="pill-green">✓ Verified Account</span>
      </div>
      <h1 class="dash-welcome">Welcome back, <span class="name-accent">{{ user.name }}</span></h1>
      <p class="dash-sub">
        Speak in Telugu, Hindi, English, or mixed speech to report civic issues or check existing tickets.
      </p>
    </div>

    <div class="dash-grid">
      <!-- Left Main Column (inspired by reference image 2) -->
      <div class="dash-main">
        <div class="hero-action-card">
          <div class="card-top-accent" />
          <div class="action-body">
            <div class="action-copy">
              <div class="action-kicker">
                <span class="green-dot" /> VOICE-FIRST REPORTING · 4+ LANGUAGES
              </div>
              <h2 class="action-title">
                Report a civic issue with your
                <span class="highlight-word">voice-first</span> assistant.
              </h2>
              <p class="action-desc">
                One guided flow from start to ticket. Speak naturally — no forms to fill out.
              </p>
              <div class="action-buttons">
                <button type="button" class="btn-start-voice" @click="$emit('navigate', 'report')">
                  Start voice report →
                </button>
                <button type="button" class="btn-view-tracker" @click="$emit('navigate', 'tracker')">
                  Track complaints
                </button>
              </div>
            </div>

            <div class="action-illustration" aria-hidden="true">
              <div class="illus-box">
                <div class="illus-mic">🎙️</div>
                <div class="illus-wave">
                  <span /><span /><span /><span />
                </div>
                <div class="illus-ticket">
                  <div class="line short" />
                  <div class="line" />
                  <div class="line med" />
                </div>
              </div>
            </div>
          </div>

          <div class="action-brief">
            <h3>How it works</h3>
            <p>
              Describe the problem (garbage, drainage, road, streetlight, or water supply) in Telugu, Hindi, English, or Tenglish/Hinglish. CivicVoice confirms the category, asks for location and duration one question at a time, and creates a trackable reference ID.
            </p>
          </div>
        </div>

        <!-- Quick Recent Complaints Preview -->
        <div class="recent-card">
          <div class="recent-head">
            <h3>Recent Civic Tickets</h3>
            <button type="button" class="link-btn" @click="$emit('navigate', 'tracker')">
              View all →
            </button>
          </div>
          <div v-if="recentComplaints.length === 0" class="recent-empty">
            No complaints loaded yet.
          </div>
          <div v-else class="recent-list">
            <div v-for="item in recentComplaints" :key="item.reference_id" class="recent-item">
              <div>
                <span class="recent-ref">{{ item.reference_id }}</span>
                <span class="recent-cat">{{ item.category }}</span>
                <div class="recent-loc">📍 {{ item.location || 'Location pending' }}</div>
              </div>
              <span class="recent-status" :class="statusClass(item.status)">
                {{ item.status }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Right Sidebar: Profile + Stats -->
      <aside class="dash-side">
        <div class="profile-card">
          <div class="profile-row">
            <div class="profile-avatar">{{ userInitial }}</div>
            <div class="profile-info">
              <div class="profile-name-row">
                <span class="profile-name">{{ user.name }}</span>
                <span class="badge-citizen">Citizen</span>
              </div>
              <div class="profile-contact">{{ user.email || user.mobile }}</div>
            </div>
          </div>
          <div class="profile-meta">
            <div><strong>Account Type:</strong> Normal Citizen</div>
            <div><strong>Access:</strong> Voice &amp; Text Reporting</div>
          </div>
          <button type="button" class="btn-signout-link" @click="$emit('logout')">
            Sign out of account
          </button>
        </div>

        <div class="stats-card">
          <div class="stats-kicker">SYSTEM OVERVIEW</div>
          <div class="stats-row">
            <div class="stat-box">
              <div class="stat-num">{{ stats.total }}</div>
              <div class="stat-lbl">Total Tickets</div>
            </div>
            <div class="stat-box">
              <div class="stat-num active">{{ stats.active }}</div>
              <div class="stat-lbl">Active</div>
            </div>
            <div class="stat-box">
              <div class="stat-num resolved">{{ stats.resolved }}</div>
              <div class="stat-lbl">Resolved</div>
            </div>
          </div>
          <button type="button" class="btn-tracker-full" @click="$emit('navigate', 'tracker')">
            Open Complaint Tracker →
          </button>
        </div>
      </aside>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { fetchComplaints } from '../api'

const props = defineProps({
  user: { type: Object, required: true },
})

defineEmits(['navigate', 'logout'])

const complaints = ref([])

const userInitial = computed(() => (props.user?.name || 'C').trim().charAt(0).toUpperCase())
const recentComplaints = computed(() => complaints.value.slice(0, 3))
const stats = computed(() => {
  const total = complaints.value.length
  const resolved = complaints.value.filter((c) => c.status === 'Resolved').length
  return { total, resolved, active: total - resolved }
})

function statusClass(status) {
  if (status === 'Resolved') return 's-resolved'
  if (status === 'In Progress') return 's-progress'
  if (status === 'Assigned') return 's-assigned'
  return 's-submitted'
}

onMounted(async () => {
  try {
    const data = await fetchComplaints()
    complaints.value = data.complaints || []
  } catch {
    complaints.value = []
  }
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 1.35rem;
}

.dash-header {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.dash-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.pill-blue,
.pill-green {
  font-size: 0.76rem;
  font-weight: 700;
  padding: 0.25rem 0.65rem;
  border-radius: var(--radius-full);
}

.pill-blue {
  background: var(--primary-soft);
  color: var(--primary);
}

.pill-green {
  background: var(--success-soft);
  color: var(--success);
}

.dash-welcome {
  font-size: 1.75rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.name-accent {
  color: var(--primary);
}

.dash-sub {
  font-size: 0.94rem;
  color: var(--text-secondary);
}

.dash-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(280px, 0.85fr);
  gap: 1.25rem;
  align-items: start;
}

@media (max-width: 900px) {
  .dash-grid {
    grid-template-columns: 1fr;
  }
}

.dash-main {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

/* Featured Card (like reference image 2) */
.hero-action-card {
  position: relative;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 18px;
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

.card-top-accent {
  height: 4px;
  background: var(--primary);
}

.action-body {
  padding: 1.6rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  flex-wrap: wrap;
}

.action-copy {
  flex: 1 1 320px;
}

.action-kicker {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  margin-bottom: 0.65rem;
}

.green-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--success);
}

.action-title {
  font-size: 1.55rem;
  font-weight: 800;
  line-height: 1.22;
  color: var(--text-primary);
  margin-bottom: 0.5rem;
}

.highlight-word {
  background: #dbeafe;
  color: var(--primary);
  padding: 0.05rem 0.45rem;
  border-radius: 8px;
}

.action-desc {
  font-size: 0.92rem;
  color: var(--text-secondary);
  margin-bottom: 1.25rem;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.btn-start-voice {
  min-height: 46px;
  padding: 0.65rem 1.35rem;
  border-radius: 10px;
  border: none;
  background: var(--primary);
  color: #ffffff;
  font-size: 0.94rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: var(--btn-bevel);
}

.btn-start-voice:hover {
  background: var(--primary-hover);
  transform: translateY(-1px);
}

.btn-view-tracker {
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

.btn-view-tracker:hover {
  background: var(--bg-muted);
}

.action-illustration {
  flex: 0 0 auto;
}

.illus-box {
  width: 210px;
  height: 126px;
  border-radius: 14px;
  background: linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%);
  border: 1px solid #c7d2fe;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.65rem;
  padding: 0 1rem;
}

.illus-mic {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #0f172a;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
}

.illus-wave {
  display: flex;
  gap: 3px;
  align-items: center;
}

.illus-wave span {
  width: 3px;
  border-radius: 2px;
  background: var(--primary);
}

.illus-wave span:nth-child(1) { height: 10px; }
.illus-wave span:nth-child(2) { height: 22px; }
.illus-wave span:nth-child(3) { height: 14px; }
.illus-wave span:nth-child(4) { height: 18px; }

.illus-ticket {
  flex: 1;
  background: #ffffff;
  border-radius: 10px;
  padding: 0.6rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  box-shadow: var(--shadow-sm);
}

.illus-ticket .line {
  height: 6px;
  border-radius: 4px;
  background: #cbd5e1;
}

.illus-ticket .line.short {
  width: 55%;
  background: var(--primary);
}

.illus-ticket .line.med {
  width: 75%;
}

.action-brief {
  padding: 1.1rem 1.6rem 1.35rem;
  border-top: 1px solid var(--border-light);
  background: #fcfdff;
}

.action-brief h3 {
  font-size: 0.92rem;
  font-weight: 700;
  margin-bottom: 0.3rem;
}

.action-brief p {
  font-size: 0.86rem;
  color: var(--text-secondary);
}

/* Recent Card */
.recent-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 16px;
  padding: 1.2rem;
  box-shadow: var(--shadow-sm);
}

.recent-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.85rem;
}

.recent-head h3 {
  font-size: 1rem;
  font-weight: 700;
}

.link-btn {
  background: none;
  border: none;
  color: var(--primary);
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
}

.recent-empty {
  font-size: 0.88rem;
  color: var(--text-muted);
}

.recent-list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.recent-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem 0.9rem;
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 12px;
}

.recent-ref {
  font-size: 0.8rem;
  font-weight: 800;
  color: var(--text-primary);
  margin-right: 0.5rem;
}

.recent-cat {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.recent-loc {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-top: 0.15rem;
}

.recent-status {
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.25rem 0.6rem;
  border-radius: var(--radius-full);
  white-space: nowrap;
}

.s-submitted { background: var(--primary-soft); color: var(--primary); }
.s-assigned { background: #f3e8ff; color: #7e22ce; }
.s-progress { background: var(--warning-soft); color: var(--warning); }
.s-resolved { background: var(--success-soft); color: var(--success); }

/* Right Sidebar */
.dash-side {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.profile-card,
.stats-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: 16px;
  padding: 1.2rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.profile-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.profile-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--lavender);
  color: var(--lavender-text);
  font-size: 1.05rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.profile-info {
  min-width: 0;
  flex: 1;
}

.profile-name-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.4rem;
}

.profile-name {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.badge-citizen {
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--success);
  background: var(--success-soft);
  padding: 0.15rem 0.5rem;
  border-radius: var(--radius-full);
}

.profile-contact {
  font-size: 0.8rem;
  color: var(--text-muted);
  word-break: break-all;
}

.profile-meta {
  font-size: 0.82rem;
  color: var(--text-secondary);
  background: var(--bg-page);
  border-radius: 10px;
  padding: 0.7rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.btn-signout-link {
  background: none;
  border: none;
  color: var(--primary);
  font-size: 0.84rem;
  font-weight: 600;
  text-align: left;
  text-decoration: underline;
  cursor: pointer;
  padding: 0;
}

.stats-kicker {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
}

.stat-box {
  background: var(--bg-page);
  border: 1px solid var(--border-light);
  border-radius: 10px;
  padding: 0.65rem 0.5rem;
  text-align: center;
}

.stat-num {
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--text-primary);
}

.stat-num.active { color: var(--primary); }
.stat-num.resolved { color: var(--success); }

.stat-lbl {
  font-size: 0.7rem;
  font-weight: 600;
  color: var(--text-muted);
}

.btn-tracker-full {
  min-height: 42px;
  border-radius: 10px;
  border: 1px solid var(--border-medium);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-tracker-full:hover {
  background: var(--bg-muted);
}
</style>
