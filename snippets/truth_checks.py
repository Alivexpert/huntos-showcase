# Excerpt from HuntOS (agents/writer/truth.py) — the model only PROPOSES resume edits; this code decides.
# No LLM is called here. A rejected edit falls back to the original resume line.

CHECKS = ("id_exists", "original_matches", "rewritable", "no_new_numbers", "no_new_names",
          "no_new_titles", "no_personal_claims", "length")

# Personal commitments only the candidate can make. They are never inferred from the resume.
_PERSONAL_CLAIMS = {
    "availability":       re.compile(r"\bavailable (immediately|now|right away|to start)\b|\bready to start\b|"
                                     r"\bstart (immediately|right away|asap)\b|\bnotice period\b", re.I),
    "relocation":         re.compile(r"\b(willing|open|happy|able) to relocate\b|\brelocation\b", re.I),
    "work authorization": re.compile(r"\bvisa\b|\bsponsorship\b|\bwork authori[sz]ation\b|\bauthori[sz]ed to work\b|"
                                     r"\bgreen card\b|\bcitizen(ship)?\b|\bh-?1b\b", re.I),
    "salary":             re.compile(r"\b(salary|compensation) (expectations?|requirements?)\b|"
                                     r"\bexpect(ing)? (a )?(salary|compensation)\b", re.I),
}


def check_rewrite(master: MasterResume, line_id: str, original: str, new: str) -> str | None:
    """Return the name of the first failing check, or None if the rewrite is accepted."""
    line = master.by_id().get(line_id)
    if line is None:
        return "id_exists"
    if _norm(original) != _norm(line.text):                 # model must quote the line it edits
        return "original_matches"
    if not line.rewritable:                                  # headings, dates, contact info are protected
        return "rewritable"
    if not new or not new.strip():
        return "length"
    if _numbers(new) - _numbers(line.text):                  # "40%" may not become "60%"
        return "no_new_numbers"
    master_lower = master.full_text().lower()
    if any(not _in_text(t, master_lower) for t in _name_terms(new)):        # no new tools / employers
        return "no_new_names"
    if line.kind == "summary" and any(not _in_text(t, master_lower) for t in _role_titles(new)):
        return "no_new_titles"                               # "AI engineer" may not become "Staff engineer"
    if _personal_claims(new, master.full_text()):
        return "no_personal_claims"
    if len(new.split()) > 2 * max(len(line.body.split()), 1):
        return "length"
    return None


# The final resume is assembled ONLY from original lines + accepted rewrites, and a truth_report.json
# (proposed / accepted / rejected with reasons / missing keywords) ships with every package.
