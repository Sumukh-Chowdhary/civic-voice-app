// Voice/text form assistance for the civic complaint form.
// Stable field ids (not fragile positions). Explicit confirmation required
// before submission — this helper NEVER submits.

export const COMPLAINT_FORM_ID = 'raise-complaint'

export const COMPLAINT_FIELDS = [
  { field: 'category', label: 'Civic issue category', type: 'dropdown', elementId: 'field-category', required: true,
    options: ['Garbage Collection', 'Blocked Drainage', 'Damaged Road', 'Broken Streetlight', 'Water Supply', 'Other'],
    target: 'category', ids: ['field-category', 'm-category'] },
  { field: 'issue', label: 'Describe the problem', type: 'textarea', elementId: 'field-issue', required: true,
    target: 'issueText', ids: ['field-issue', 'm-issue'] },
  { field: 'location', label: 'Location (street / colony / ward / landmark)', type: 'text', elementId: 'm-location',
    required: true, target: 'location', ids: ['m-location', 'field-location'] },
  { field: 'duration', label: 'How long it has been happening', type: 'text', elementId: 'm-duration', required: true,
    target: 'duration', ids: ['m-duration', 'field-duration'] },
  { field: 'details', label: 'Additional details', type: 'textarea', elementId: 'm-details', required: false,
    target: 'details', ids: ['m-details', 'field-details'] },
]

const FIELD_BY_NAME = new Map()
for (const f of COMPLAINT_FIELDS) {
  FIELD_BY_NAME.set(f.field, f)
  FIELD_BY_NAME.set(f.target, f)
  for (const id of f.ids) FIELD_BY_NAME.set(id, f)
}

export function getFieldSchema(name) {
  return FIELD_BY_NAME.get(name) || null
}

export function listFields() {
  return COMPLAINT_FIELDS.map((f) => ({ ...f }))
}

// Validate a value for a field; returns { valid, error }.
export function validateField(field, value) {
  const schema = getFieldSchema(field)
  const v = (value == null ? '' : String(value)).trim()
  if (!schema) return { valid: false, error: `Unknown field: ${field}` }
  if (schema.required && !v) return { valid: false, error: `${schema.label} is required.` }
  if (schema.type === 'dropdown' && schema.options && v && !schema.options.includes(v)) {
    return { valid: false, error: `${schema.label} must be one of: ${schema.options.join(', ')}.` }
  }
  return { valid: true, error: null }
}

// Compute missing required fields given current values.
export function missingFields(values = {}) {
  return COMPLAINT_FIELDS.filter((f) => {
    if (!f.required) return false
    const v = values[f.target] ?? values[f.field]
    return v == null || String(v).trim() === ''
  }).map((f) => f.field)
}

// Apply a single field to a form object (by stable target), never submits.
export function applyField(values, field, value) {
  const schema = getFieldSchema(field)
  if (!schema) return { ok: false, error: `Unknown field: ${field}`, values }
  const { valid, error } = validateField(field, value)
  const next = { ...values, [schema.target]: value }
  return { ok: valid, error, values: next, field: schema.field, elementId: schema.elementId }
}

// Map backend suggested/extracted values onto form targets.
export function mapExtracted(extracted = {}) {
  const out = {}
  if (extracted.category) out.category = extracted.category
  if (extracted.issue || extracted.issue_text) out.issueText = extracted.issue || extracted.issue_text
  if (extracted.location) out.location = extracted.location
  if (extracted.duration) out.duration = extracted.duration
  if (extracted.details) out.details = extracted.details
  return out
}
