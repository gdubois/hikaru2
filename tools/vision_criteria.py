#!/usr/bin/env python3
"""Per-screen LLM-vision criteria for the English build.

Each entry lists ATOMIC, observable checks (judge guidance: booleans about
facts, not vibes). `expect` strings must be legibly visible on the EN shot;
`forbid_japanese` / `forbid_clip` / `forbid_garble` apply to every screen.
Screens not listed here still get the three global forbids plus a generic
"is this the expected screen" check via the route comment in qa_tour.
Screens are shot screenkey-resolved (tools/qa_shots.shot) by
tools/vision_gate.py; judging runs in the eval kernel (judge_batch).
"""
# screen -> expected legible English strings (exact substrings on screen)
EXPECT = {
    "boot": ["KONAMI"],
    "title": [],
    "name_entry": ["BOY", "GIRL"],
    "name_entry_female": ["BOY", "GIRL"],
    "name_entry_typed": ["bb99"],
    "survival_course": ["SURVIVAL", "COURSES", "STAGE 01", "EASY", "NORMAL", "HARD"],
    "survival_game": [],
    "campaign_story": [],
    "menu": [],
    "menu_warp": [],
    "mgmt": [],
    "rankrec": [],
    "options": ["Gender / Sex", "Rename", "Erase Data", "Key Setup"],
    "rename_confirm": ["Change your name", "Is that OK?", "Yes", "No"],
    "champion": [],
    "freeplay": [],
    "server": [],
    "freeplay_game": [],
    "freeplay_counters": ["W", "D"],
    "freeplay_nigiri": ["ODD"],
    "freeplay_menu": [],
    "freeplay_resign": [],
    "freeplay_quit": [],
    "freeplay_badge": ["OPEN"],
    "freeplay_options": ["Game options"],
    "collection": [],
    "campaign_tutorial": [],
    "campaign_quiz": [],
}
# Extra atomic bool questions per screen: id -> question text.
EXTRA = {
    "name_entry_typed": {
        "pill_narrow": "The pill shows the typed name in the same narrow font as body text (letters touch neither each other nor the pill edges, no wide/double-width glyphs)?",
        "cursor_after": "The yellow circular cursor sits immediately to the right of the last typed character, not over a character?",
    },
    "survival_course": {
        "panel_lines_clean": "The left course panel lines (rank, stones, komi) are single, non-overlapping lines of text?",
    },
    "options": {
        "footer_complete": "The bottom footer reads fully ' Gender / Sex' with no clipped first letter?",
    },
    "rename_confirm": {
        "dialog_english": "The dialog box contains only English text and two selectable options?",
    },
}
