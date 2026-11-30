// Centralized navigation registry (frontend mirror of backend navigation_registry.py).
// ONLY these registered internal targets may be navigated to. Never navigate to
// arbitrary URLs from a model response. `view` = existing App.vue `currentView`.

export const NAVIGATION_REGISTRY = [
  { name: 'landing', title: 'Home / Landing', view: 'landing', route: 'landing', protected: false,
    description: 'Public landing page introducing CivicVoice.', elementId: 'app',
    aliases: ['landing page', 'welcome page', 'start page'] },
  { name: 'login', title: 'Login', view: 'login', route: 'login', protected: false,
    description: 'Sign in with your identifier and password.', elementId: 'app',
    aliases: ['log in', 'sign in', 'login page'] },
  { name: 'register', title: 'Register', view: 'register', route: 'register', protected: false,
    description: 'Create a citizen account.', elementId: 'app',
    aliases: ['sign up', 'register page', 'create account', 'registration'] },
  { name: 'home', title: 'Home', view: 'home', route: 'home', protected: true,
    description: 'Authenticated dashboard: welcome, stats, recent complaints.', elementId: 'app',
    aliases: ['dashboard', 'main page', 'home page', 'go home', 'back to home'] },
  { name: 'complaint-registration', title: 'Raise Complaint', view: 'home', route: 'home', protected: true,
    description: 'Open the complaint registration form (voice-guided or manual).',
    elementId: 'btn-raise-complaint', opens: 'RaiseComplaintModal',
    aliases: ['raise complaint', 'report a complaint', 'new complaint', 'register complaint',
              'complaint registration', 'open complaint registration', 'report issue', 'report problem',
              'file complaint', 'complaint form', 'add complaint'] },
  { name: 'my-complaints', title: 'My Complaints', view: 'my-complaints', route: 'my-complaints', protected: true,
    description: 'Your complaints and their status.', elementId: 'app',
    aliases: ['my complaints', 'my tickets', 'my issues', 'complaint history', 'open my complaints'] },
  { name: 'all-complaints', title: 'All Active Complaints', view: 'all-complaints', route: 'all-complaints', protected: true,
    description: 'All active city-wide complaints.', elementId: 'app',
    aliases: ['all complaints', 'all active complaints', 'city complaints', 'active complaints'] },
  { name: 'status', title: 'Complaint Status', view: 'my-complaints', route: 'my-complaints', protected: true,
    description: 'Check the status of your complaints / reference id.', elementId: 'app',
    aliases: ['status', 'check status', 'complaint status', 'track', 'track complaints',
              'where is my complaint', 'show me the status section'] },
  { name: 'settings', title: 'Settings', view: 'home', route: 'home', protected: true,
    description: 'Language & voice settings.', elementId: 'app', opens: 'SettingsModal',
    aliases: ['settings', 'open settings', 'preferences', 'voice settings', 'language settings', 'change language'] },
  { name: 'help', title: 'Help', view: 'help', route: 'help', protected: false,
    description: 'Grounded help & FAQ about using CivicVoice.', elementId: 'app',
    aliases: ['help', 'help page', 'faq', 'how do i', 'support'] },
]

const BY_NAME = new Map(NAVIGATION_REGISTRY.map((t) => [t.name, t]))

export const TARGET_NAMES = NAVIGATION_REGISTRY.map((t) => t.name)

export function isValidTarget(name) {
  return BY_NAME.has(name)
}

export function getTarget(name) {
  return BY_NAME.get(name) || null
}

// Resolve a requested target name/route/alias to a registered entry, or null.
export function validateTarget(name) {
  if (!name) return null
  const key = String(name).trim().toLowerCase()
  if (BY_NAME.has(key)) return BY_NAME.get(key)
  return NAVIGATION_REGISTRY.find(
    (t) => t.view.toLowerCase() === key || t.route.toLowerCase() === key || t.title.toLowerCase() === key,
  ) || null
}

// Highlight + scroll to a registered element; never fragile coordinates.
export function highlightElement(elementId, { duration = 2600 } = {}) {
  if (typeof document === 'undefined') return
  const el = document.getElementById(elementId)
  if (!el) return
  el.classList.add('cv-assistant-highlight')
  el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  window.setTimeout(() => el.classList.remove('cv-assistant-highlight'), duration)
}
