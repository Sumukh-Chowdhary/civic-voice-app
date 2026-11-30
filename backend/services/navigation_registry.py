"""Centralized navigation registry.

The ONLY targets the assistant may navigate to. Never navigate to arbitrary
URLs from a model response; every target is validated here. Names match the
existing Vue app views (App.vue `currentView`) + highlightable section ids.
The frontend NavigationRegistry.js mirrors this list.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# Existing app views (App.vue) + one grounded help view.
NAVIGATION_REGISTRY: List[Dict[str, Any]] = [
    {
        "name": "landing",
        "title": "Home / Landing",
        "route": "landing",
        "protected": False,
        "description": "Public landing page introducing CivicVoice.",
        "aliases": ["landing page", "welcome page", "start page"],
        "element_id": "app",
    },
    {
        "name": "login",
        "title": "Login",
        "route": "login",
        "protected": False,
        "description": "Sign in with your identifier and password.",
        "aliases": ["log in", "sign in", "login page"],
        "element_id": "app",
    },
    {
        "name": "register",
        "title": "Register",
        "route": "register",
        "protected": False,
        "description": "Create a citizen account.",
        "aliases": ["sign up", "register page", "create account", "registration"],
        "element_id": "app",
    },
    {
        "name": "home",
        "title": "Home",
        "route": "home",
        "protected": True,
        "description": "Authenticated dashboard: welcome, stats, recent complaints.",
        "aliases": ["dashboard", "main page", "home page", "go home", "back to home"],
        "element_id": "app",
    },
    {
        "name": "complaint-registration",
        "title": "Raise Complaint",
        "route": "home",
        "protected": True,
        "description": "Open the complaint registration form (voice-guided or manual).",
        "aliases": ["raise complaint", "report a complaint", "new complaint",
                    "register complaint", "complaint registration", "open complaint registration",
                    "report issue", "report problem", "file complaint", "complaint form", "add complaint"],
        "element_id": "btn-raise-complaint",
        "opens": "RaiseComplaintModal",
    },
    {
        "name": "my-complaints",
        "title": "My Complaints",
        "route": "my-complaints",
        "protected": True,
        "description": "Your complaints and their status (scope=mine).",
        "aliases": ["my complaints", "my tickets", "my issues", "complaint history",
                    "open my complaints", "show my complaints"],
        "element_id": "app",
    },
    {
        "name": "all-complaints",
        "title": "All Active Complaints",
        "route": "all-complaints",
        "protected": True,
        "description": "All active city-wide complaints (scope=active).",
        "aliases": ["all complaints", "all active complaints", "city complaints",
                    "everyone complaints", "active complaints"],
        "element_id": "app",
    },
    {
        "name": "status",
        "title": "Complaint Status",
        "route": "my-complaints",
        "protected": True,
        "description": "Check the status of your complaints / reference id.",
        "aliases": ["status", "check status", "complaint status", "track",
                    "track complaints", "where is my complaint", "show me the status section"],
        "element_id": "app",
    },
    {
        "name": "settings",
        "title": "Settings",
        "route": "home",
        "protected": True,
        "description": "Language & voice settings.",
        "aliases": ["settings", "open settings", "preferences", "voice settings",
                    "language settings", "change language"],
        "element_id": "app",
        "opens": "SettingsModal",
    },
    {
        "name": "help",
        "title": "Help",
        "route": "help",
        "protected": False,
        "description": "Grounded help & FAQ about using CivicVoice.",
        "aliases": ["help", "help page", "faq", "how do i", "support"],
        "element_id": "app",
    },
]

_BY_NAME = {t["name"]: t for t in NAVIGATION_REGISTRY}


def list_targets() -> List[Dict[str, Any]]:
    return list(NAVIGATION_REGISTRY)


def target_names() -> List[str]:
    return list(_BY_NAME.keys())


def is_valid_target(name: str) -> bool:
    return name in _BY_NAME


def get_target(name: str) -> Optional[Dict[str, Any]]:
    return _BY_NAME.get(name)


def validate_target(name: Optional[str]) -> Optional[Dict[str, Any]]:
    """Return registry entry only if `name` is a registered internal target."""
    if not name:
        return None
    key = str(name).strip().lower()
    if key in _BY_NAME:
        return _BY_NAME[key]
    # tolerate route form
    for t in NAVIGATION_REGISTRY:
        if t["route"].lower() == key or t["title"].lower() == key:
            return t
    return None
