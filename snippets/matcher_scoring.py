# Excerpt from HuntOS (agents/matcher/matcher.py) — fit score = 40% embedding similarity + 60% LLM judgement.
# The static prompt prefix (scoring rules + resume) is cached, so each job only pays for its own text.
# If the LLM call fails, the score degrades to embedding-only and the rationale says so.

def _score_job(self, job) -> tuple[float, str, list]:
    # 1. Embedding similarity: JD vs. resume sections in a local ChromaDB collection
    try:
        desc = job.description[:800] if job.description else job.title
        results = self._collection.query(query_texts=[desc], n_results=3, include=["distances"])
        d = min(results["distances"][0]) if results["distances"] else 2.0
        # Default embedding function returns L2 distance on unit vectors: cos = 1 - L2²/2
        cosine_sim = max(0.0, min(1.0, 1.0 - (d ** 2) / 2.0))
    except Exception:
        cosine_sim = 0.5

    # 2. LLM judgement with a written rationale
    job_block = (
        f"\nJob: {job.title} @ {job.company} | {job.location}"
        f"\nRemote: {job.remote} | Salary: {salary_str(job)}"
        f"\nEmbedding sim: {cosine_sim:.2f}"
        f"\nJD (first 500 chars): {(job.description or '')[:500]}"
    )
    try:
        response = client.messages.create(
            model=MODEL_REASONING, max_tokens=128,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": self._static_prefix,          # identical for every job in a run
                 "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": job_block},                   # job-specific, not cached
            ]}],
        )
        log_usage(...)  # input / output / cache-read / cache-write tokens → cost dashboard
        data = json.loads(strip_fences(response.content[0].text))
        llm_score, rationale = float(data.get("score", 0.5)), data.get("rationale", "")
        required_skills = data.get("skills", [])
    except Exception as e:
        llm_score, rationale, required_skills = cosine_sim, f"LLM scoring failed ({e}); embedding only", []

    # 3. Blend
    final = round(cosine_sim * 0.4 + llm_score * 0.6, 3)
    return final, rationale, required_skills
