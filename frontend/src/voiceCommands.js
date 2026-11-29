/**
 * Global Voice Command Keyword Library (English + Telugu + Tenglish).
 * Maps natural spoken phrases to app-wide navigation, settings, and actions.
 */

const COMMAND_RULES = [
  {
    action: 'set_lang_telugu',
    keywords: [
      'set telugu', 'switch to telugu', 'always telugu', 'prefer telugu',
      'use telugu', 'telugu language', 'telugu mode',
      'తెలుగు పెట్టు', 'తెలుగు కావాలి', 'తెలుగులో', 'తెలుగు భాష',
    ],
  },
  {
    action: 'set_lang_english',
    keywords: [
      'set english', 'switch to english', 'always english', 'prefer english',
      'use english', 'english language', 'english mode',
      'ఇంగ్లీష్ పెట్టు', 'ఇంగ్లీష్ కావాలి',
    ],
  },
  {
    action: 'open_settings',
    keywords: [
      'settings', 'open settings', 'preferences', 'language settings',
      'change language', 'voice settings', 'setting',
      'సెట్టింగ్స్', 'సెట్టింగ్', 'భాష మార్చు',
    ],
  },
  {
    action: 'raise_complaint',
    keywords: [
      'raise complaint', 'new complaint', 'report issue', 'report problem',
      'file complaint', 'add complaint', 'raise a complaint', 'complaint',
      'ఫిర్యాదు', 'కొత్త ఫిర్యాదు', 'సమస్య చెప్పు', 'కంప్లైంట్',
    ],
  },
  {
    action: 'all_complaints',
    keywords: [
      'all complaints', 'all active complaints', 'active complaints',
      'city complaints', 'everyone complaints',
      'అన్ని ఫిర్యాదులు', 'యాక్టివ్ ఫిర్యాదులు',
    ],
  },
  {
    action: 'my_complaints',
    keywords: [
      'status', 'check status', 'my complaints', 'my tickets', 'track',
      'track complaints', 'complaint status', 'history', 'my issues',
      'నా ఫిర్యాదులు', 'స్థితి', 'స్టేటస్', 'నా టికెట్లు',
    ],
  },
  {
    action: 'go_home',
    keywords: [
      'home', 'go home', 'dashboard', 'main page', 'home page',
      'హోమ్', 'మొదటి పేజీ',
    ],
  },
  {
    action: 'logout',
    keywords: [
      'logout', 'log out', 'sign out', 'exit account',
      'లాగ్ అవుట్', 'బయటకు వెళ్ళు',
    ],
  },
]

export function matchVoiceCommand(transcript) {
  const raw = (transcript || '').trim()
  const lower = raw.toLowerCase()
  if (!raw) return null

  for (const rule of COMMAND_RULES) {
    for (const kw of rule.keywords) {
      if (lower.includes(kw) || raw.includes(kw)) {
        return { action: rule.action, transcript: raw, matched: kw }
      }
    }
  }
  return null
}
