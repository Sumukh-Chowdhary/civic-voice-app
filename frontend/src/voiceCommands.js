/**
 * Global Voice Command Keyword Library (English + Telugu + Tenglish).
 * Maps spoken phrases to app-wide actions AND powers the interactive Commands Directory.
 */

export const COMMAND_LIBRARY = [
  {
    action: 'raise_complaint',
    title: 'Raise Complaint (Voice)',
    teTitle: 'ఫిర్యాదు చేయండి (వాయిస్)',
    description: 'Opens the hands-free voice complaint form.',
    teDescription: 'వాయిస్ ద్వారా ఫిర్యాదు ఫారమ్‌ను తెరుస్తుంది.',
    examples: ['"Raise complaint"', '"ఫిర్యాదు"'],
    keywords: [
      'raise complaint', 'new complaint', 'report issue', 'report problem',
      'file complaint', 'add complaint', 'raise a complaint', 'complaint',
      'ఫిర్యాదు', 'కొత్త ఫిర్యాదు', 'సమస్య చెప్పు', 'కంప్లైంట్',
    ],
  },
  {
    action: 'raise_manual',
    title: 'Raise Complaint (Manual)',
    teTitle: 'ఫిర్యాదు చేయండి (మాన్యువల్)',
    description: 'Opens the manual complaint form for typing.',
    teDescription: 'టైప్ చేసి ఫిర్యాదు చేసే ఫారమ్‌ను తెరుస్తుంది.',
    examples: ['"Manual form"', '"మాన్యువల్ ఫారమ్"'],
    keywords: [
      'manual form', 'fill manually', 'type complaint', 'manual complaint',
      'మాన్యువల్ ఫారమ్', 'మాన్యువల్',
    ],
  },
  {
    action: 'my_complaints',
    title: 'My Complaints / Status',
    teTitle: 'నా ఫిర్యాదులు / స్థితి',
    description: 'View and track your submitted complaints.',
    teDescription: 'మీరు చేసిన ఫిర్యాదుల స్థితిని చూడండి.',
    examples: ['"Status"', '"My complaints"', '"నా ఫిర్యాదులు"'],
    keywords: [
      'status', 'check status', 'my complaints', 'my tickets', 'track',
      'track complaints', 'complaint status', 'history', 'my issues',
      'నా ఫిర్యాదులు', 'స్థితి', 'స్టేటస్', 'నా టికెట్లు',
    ],
  },
  {
    action: 'all_complaints',
    title: 'All Active Complaints',
    teTitle: 'అన్ని యాక్టివ్ ఫిర్యాదులు',
    description: 'View all unresolved civic issues.',
    teDescription: 'పరిష్కారం కాని అన్ని ఫిర్యాదులను చూడండి.',
    examples: ['"All complaints"', '"అన్ని ఫిర్యాదులు"'],
    keywords: [
      'all complaints', 'all active complaints', 'active complaints',
      'city complaints', 'everyone complaints',
      'అన్ని ఫిర్యాదులు', 'యాక్టివ్ ఫిర్యాదులు',
    ],
  },
  {
    action: 'filter_open',
    title: 'Open Complaints',
    teTitle: 'ఓపెన్ ఫిర్యాదులు',
    description: 'Show all open / unresolved complaints.',
    teDescription: 'పరిష్కారం కాని ఓపెన్ ఫిర్యాదులను చూపిస్తుంది.',
    examples: ['"Show open"', '"ఓపెన్ చూపించు"'],
    keywords: ['show open', 'open ones', 'open complaints', 'unresolved', 'ఓపెన్ చూపించు', 'ఓపెన్'],
  },
  {
    action: 'filter_in_progress',
    title: 'In-Progress Complaints',
    teTitle: 'పురోగతిలో ఉన్న ఫిర్యాదులు',
    description: 'Open your complaints filtered to In Progress.',
    teDescription: 'పురోగతిలో ఉన్న మీ ఫిర్యాదులను చూపిస్తుంది.',
    examples: ['"In progress"', '"పురోగతిలో"'],
    keywords: ['in progress', 'pending complaints', 'ongoing', 'పురోగతిలో'],
  },
  {
    action: 'filter_resolved',
    title: 'Closed / Resolved Complaints',
    teTitle: 'పరిష్కరించబడిన ఫిర్యాదులు',
    description: 'Open your complaints filtered to Closed / Resolved.',
    teDescription: 'పరిష్కరించబడిన మీ ఫిర్యాదులను చూపిస్తుంది.',
    examples: ['"Show closed"', '"Resolved"', '"పరిష్కరించబడినవి"'],
    keywords: ['show closed', 'closed ones', 'closed complaints', 'show resolved', 'resolved complaints', 'completed', 'పరిష్కరించబడినవి'],
  },
  {
    action: 'open_settings',
    title: 'Open Settings',
    teTitle: 'సెట్టింగ్స్ తెరవండి',
    description: 'Open display & global language settings.',
    teDescription: 'భాష మరియు వాయిస్ సెట్టింగ్స్ తెరుస్తుంది.',
    examples: ['"Settings"', '"సెట్టింగ్స్"'],
    keywords: [
      'settings', 'open settings', 'preferences', 'language settings',
      'change language', 'voice settings', 'setting',
      'సెట్టింగ్స్', 'సెట్టింగ్', 'భాష మార్చు',
    ],
  },
  {
    action: 'set_lang_telugu',
    title: 'Switch Website to Telugu',
    teTitle: 'వెబ్‌సైట్‌ను తెలుగులోకి మార్చండి',
    description: 'Switches the entire website and voice to Telugu.',
    teDescription: 'మొత్తం వెబ్‌సైట్ మరియు వాయిస్‌ను తెలుగులోకి మారుస్తుంది.',
    examples: ['"Set Telugu"', '"తెలుగు పెట్టు"'],
    keywords: [
      'set telugu', 'switch to telugu', 'always telugu', 'prefer telugu',
      'use telugu', 'telugu language', 'telugu mode',
      'తెలుగు పెట్టు', 'తెలుగు కావాలి', 'తెలుగులో', 'తెలుగు భాష',
    ],
  },
  {
    action: 'set_lang_english',
    title: 'Switch Website to English',
    teTitle: 'వెబ్‌సైట్‌ను ఇంగ్లీషులోకి మార్చండి',
    description: 'Switches the entire website and voice to English.',
    teDescription: 'మొత్తం వెబ్‌సైట్ మరియు వాయిస్‌ను ఇంగ్లీషులోకి మారుస్తుంది.',
    examples: ['"Set English"', '"ఇంగ్లీష్ పెట్టు"'],
    keywords: [
      'set english', 'switch to english', 'always english', 'prefer english',
      'use english', 'english language', 'english mode',
      'ఇంగ్లీష్ పెట్టు', 'ఇంగ్లీష్ కావాలి',
    ],
  },
  {
    action: 'refresh_data',
    title: 'Refresh Complaints',
    teTitle: 'ఫిర్యాదులను రిఫ్రెష్ చేయండి',
    description: 'Reloads the latest complaint status from the server.',
    teDescription: 'తాజా ఫిర్యాదుల స్థితిని రీలోడ్ చేస్తుంది.',
    examples: ['"Refresh"', '"రిఫ్రెష్"'],
    keywords: ['refresh', 'reload', 'update list', 'రిఫ్రెష్'],
  },
  {
    action: 'go_home',
    title: 'Go to Home',
    teTitle: 'హోమ్‌కు వెళ్ళండి',
    description: 'Returns to the main Home dashboard.',
    teDescription: 'ప్రధాన హోమ్ పేజీకి వెళ్తుంది.',
    examples: ['"Home"', '"హోమ్"'],
    keywords: ['home', 'go home', 'dashboard', 'main page', 'home page', 'హోమ్', 'మొదటి పేజీ'],
  },
  {
    action: 'logout',
    title: 'Logout',
    teTitle: 'లాగ్ అవుట్',
    description: 'Signs out of your citizen account.',
    teDescription: 'మీ ఖాతా నుండి లాగ్ అవుట్ అవుతుంది.',
    examples: ['"Logout"', '"లాగ్ అవుట్"'],
    keywords: ['logout', 'log out', 'sign out', 'exit account', 'లాగ్ అవుట్', 'బయటకు వెళ్ళు'],
  },
]

export function matchVoiceCommand(transcript) {
  const raw = (transcript || '').trim()
  const lower = raw.toLowerCase()
  if (!raw) return null

  for (const rule of COMMAND_LIBRARY) {
    for (const kw of rule.keywords) {
      if (lower.includes(kw) || raw.includes(kw)) {
        return { action: rule.action, transcript: raw, matched: kw }
      }
    }
  }
  return null
}
