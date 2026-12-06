"""
PRISM API — FastAPI server exposing ranking endpoints
Run: uvicorn api:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import os
from src.ranker import load_candidates, score, reasoning, skill_hits
from src.jd_parser import parse_jd

app = FastAPI(title="PRISM API", version="1.0.0", description="Intelligent Candidate Ranking")

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class RankRequest(BaseModel):
    jd_text: str | None = Field(default=None, max_length=20000)
    top_n: int = Field(default=100, ge=1, le=1000)


@app.get("/")
def root():
    return {"service": "PRISM", "status": "online", "team": "Recursive Mind"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/rank")
def rank(req: RankRequest):
    """Return top_n ranked candidates for the default JD (or provided JD text)."""
    jl_path = os.getenv("CANDIDATES_JSONL", "data/demo_candidates.jsonl")
    if not os.path.isfile(jl_path):
        raise HTTPException(status_code=404, detail="candidates.jsonl not found")

    try:
        candidates = load_candidates(jl_path)
    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    scored = sorted(
        ((c['candidate_id'], score(c), c) for c in candidates),
        key=lambda x: (-x[1], x[0])
    )[:req.top_n]

    hi, lo = scored[0][1], scored[-1][1]
    span   = hi - lo if hi != lo else 1

    results = []
    for i, (cid, raw, c) in enumerate(scored):
        p   = c.get('profile', {})
        sig = c.get('redrob_signals', {})
        h   = skill_hits(c)
        results.append({
            'rank':                  i + 1,
            'candidate_id':          cid,
            'score':                 round(0.5 + 0.499 * (raw - lo) / span, 4),
            'current_title':         p.get('current_title'),
            'years_of_experience':   p.get('years_of_experience'),
            'location':              p.get('location'),
            'open_to_work':          sig.get('open_to_work_flag'),
            'notice_period_days':    sig.get('notice_period_days'),
            'recruiter_response_rate': round(sig.get('recruiter_response_rate', 0), 2),
            'last_active_date':      sig.get('last_active_date'),
            'matched_skills':        [k for k, v in h.items() if v],
            'reasoning':             reasoning(c),
        })

    jd_parsed = parse_jd(req.jd_text) if req.jd_text else None

    return {
        "total_candidates_scored": len(candidates),
        "returned":                len(results),
        "jd_analysis":             jd_parsed,
        "ranked_candidates":       results,
    }


@app.get("/candidate/{candidate_id}")
def get_candidate(candidate_id: str):
    jl_path = os.getenv("CANDIDATES_JSONL", "data/demo_candidates.jsonl")
    if not os.path.isfile(jl_path):
        raise HTTPException(status_code=404, detail="candidates.jsonl not found")
    try:
        candidates = load_candidates(jl_path)
    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    for candidate in candidates:
        if candidate['candidate_id'] == candidate_id:
            hits = skill_hits(candidate)
            return {
                **candidate,
                'prism_score': round(score(candidate), 2),
                'matched_skills': [key for key, value in hits.items() if value],
                'reasoning': reasoning(candidate),
            }
    raise HTTPException(status_code=404, detail=f"{candidate_id} not found")
