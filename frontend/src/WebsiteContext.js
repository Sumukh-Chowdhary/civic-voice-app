// Frontend context synchronization for the assistant.
// Keeps current route/page/form/conversation state in sync.
import { reactive } from 'vue'

export const websiteContext = reactive({
  route: 'landing',
  page: 'Landing',
  title: 'CivicVoice',
  availableActions: [],
  currentForm: null,        // { id, fields: [...], values: {...}, ... }
  completedFields: [],
  missingFields: [],
  conversationState: 'idle',
})

export function setRoute(route, page, title) {
  websiteContext.route = route
  if (page !== undefined) websiteContext.page = page
  if (title !== undefined) websiteContext.title = title
}

export function setAvailableActions(actions) {
  websiteContext.availableActions = actions || []
}

export function setFormState(formState) {
  websiteContext.currentForm = formState || null
  websiteContext.completedFields = (formState && formState.completedFields) || []
  websiteContext.missingFields = (formState && formState.missingFields) || []
}

export function clearFormState() {
  websiteContext.currentForm = null
  websiteContext.completedFields = []
  websiteContext.missingFields = []
}

export function setConversationState(state) {
  websiteContext.conversationState = state || 'idle'
}

// Plain snapshot to send to the backend.
export function contextSnapshot() {
  return {
    route: websiteContext.route,
    page: websiteContext.page,
    title: websiteContext.title,
    available_actions: [...websiteContext.availableActions],
    form: websiteContext.currentForm,
    completed_fields: [...websiteContext.completedFields],
    missing_fields: [...websiteContext.missingFields],
    conversation_state: websiteContext.conversationState,
  }
}
