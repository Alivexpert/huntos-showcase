# Excerpt from HuntOS (api/services/ask.py) — the ONLY tool the "ask your data" chat agent has.
# Safety lives in the database layer, not in the prompt: even a confused or prompt-injected model
# can't write, can't read other tables, and never sees free-text notes.

ALLOWED_TABLES = {"episodic": {"applications", "application_events"}, "reasoning": {"traces"}}
BLANKED = {("applications", "notes"), ("applications", "outcome_reason")}   # recruiter names, salary talk


def run_sql(database: str, sql: str) -> dict:
    stmt = sql.strip().rstrip(";").strip()
    if ";" in stmt or not re.match(r"(?is)^\s*(select|with)\b", stmt):
        raise AskError("only a single SELECT statement is allowed")
    allowed = ALLOWED_TABLES[database]

    def authorizer(action, table, column, _db, _trigger):
        if action == sqlite3.SQLITE_READ:
            if table not in allowed:
                return sqlite3.SQLITE_DENY                      # other tables: query fails
            return sqlite3.SQLITE_IGNORE if (table, column) in BLANKED else sqlite3.SQLITE_OK  # notes → NULL
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY                              # INSERT/UPDATE/DELETE/PRAGMA/ATTACH...

    conn = sqlite3.connect(f"file:{DATABASES[database].as_posix()}?mode=ro", uri=True)   # read-only handle too
    try:
        conn.set_authorizer(authorizer)
        cur = conn.execute(stmt)
        cols = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.Error as e:
        raise AskError(f"SQL error: {e}") from e               # returned to the model as an is_error tool_result
    finally:
        conn.close()
    return {"columns": cols, "rows": rows[:MAX_ROWS], "truncated": len(rows) > MAX_ROWS}

# Tested: DELETE, UPDATE, "SELECT 1; DROP ...", ATTACH, PRAGMA and non-allow-listed tables are all rejected,
# and notes come back as NULL.
