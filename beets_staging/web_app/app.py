import os
import json
import shutil
import subprocess
from fastapi import FastAPI, HTTPException, Form
import requests
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
from beets_staging import db

app = FastAPI()
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

DB_PATH = os.environ.get("BEETS_STAGING_DB", os.path.expanduser("~/.config/beets/staging.db"))
db.init_db(DB_PATH)

class CandidateOut(BaseModel):
    id: int
    mbid: Optional[str]
    title: Optional[str]
    artist: Optional[str]
    year: Optional[str]
    cover_art: Optional[str]

class AlbumOut(BaseModel):
    id: int
    title: Optional[str]
    artist: Optional[str]
    path: Optional[str]
    status: str
    selected_mbid: Optional[str]
    custom: dict
    candidates: List[CandidateOut] = []

@app.get("/review", response_class=HTMLResponse)
def review_page():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))

@app.get("/api/pending")
def list_pending():
    sess = db.get_session(DB_PATH)
    rows = sess.query(db.Album).filter(db.Album.status == "pending").all()
    out = []
    for a in rows:
        cand_rows = sess.query(db.Candidate).filter(db.Candidate.album_id == a.id).all()
        cands = []
        for c in cand_rows:
            cands.append({
                "id": c.id,
                "mbid": c.mbid,
                "title": c.title,
                "artist": c.artist,
                "year": c.year,
                "cover_art": c.cover_art
            })
        out.append({
            "id": a.id,
            "title": a.title,
            "artist": a.artist,
            "path": a.path,
            "status": a.status,
            "selected_mbid": a.selected_mbid,
            "custom": json.loads(a.custom or "{}"),
            "candidates": cands
        })
    return out

@app.post("/api/album/{album_id}/approve")
def approve_album(album_id: int, candidate_id: Optional[int] = Form(None), source: Optional[str] = Form(""), quality: Optional[str] = Form(""), playlist: Optional[str] = Form(""), finalize: Optional[bool] = Form(False)):
    sess = db.get_session(DB_PATH)
    album = sess.query(db.Album).filter(db.Album.id == album_id).first()
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    candidate = None
    if candidate_id:
        candidate = sess.query(db.Candidate).filter(db.Candidate.id == candidate_id).first()
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        album.selected_mbid = candidate.mbid
    album.status = "approved"
    album.custom = json.dumps({"source": source, "quality": quality, "playlist": playlist})
    sess.add(album)
    sess.commit()

    # Optionally finalize now (calls beets import --id MBID <folder>)
    if finalize and album.selected_mbid:
        folder = album.path
        try:
            subprocess.run(["beet", "import", "--id", album.selected_mbid, folder], check=True)
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail=f"beet import failed: {e}")
    return {"status": "ok", "album_id": album_id}

@app.post("/api/album/{album_id}/finalize")
def finalize_album(album_id: int):
    """Finalize an approved album by running `beet import --id <mbid> <folder>`.
    Returns the subprocess output or an error.
    """
    sess = db.get_session(DB_PATH)
    album = sess.query(db.Album).filter(db.Album.id == album_id).first()
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    if album.status != "approved" or not album.selected_mbid:
        raise HTTPException(status_code=400, detail="Album must be approved with selected MBID before finalizing")
    folder = album.path
    try:
        res = subprocess.run(["beet", "import", "--id", album.selected_mbid, folder], check=True, capture_output=True, text=True)
        return {"status": "ok", "stdout": res.stdout, "stderr": res.stderr}
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"beet import failed: {e.stderr or str(e)}")

@app.get("/api/search")
def search_mb(q: str):
    """Simple proxy to MusicBrainz release search. Returns up to 10 releases."""
    if not q:
        raise HTTPException(status_code=400, detail="query parameter 'q' required")
    url = "https://musicbrainz.org/ws/2/release/"
    try:
        r = requests.get(url, params={"fmt": "json", "query": q}, headers={"User-Agent": "beets-staging/0.1 (example)"}, timeout=10)
        r.raise_for_status()
        data = r.json()
        out = []
        for rel in data.get("releases", [])[:10]:
            mbid = rel.get("id")
            title = rel.get("title")
            artist_credit = ", ".join([a.get("name") for a in rel.get("artist-credit", [])]) if rel.get("artist-credit") else ""
            year = rel.get("date", "")[:4]
            cover = f"https://coverartarchive.org/release/{mbid}/front-250" if mbid else ""
            out.append({"mbid": mbid, "title": title, "artist": artist_credit, "year": year, "cover": cover})
        return out
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=str(e))

@app.post("/api/album/{album_id}/reject")
def reject_album(album_id: int):
    sess = db.get_session(DB_PATH)
    album = sess.query(db.Album).filter(db.Album.id == album_id).first()
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    album.status = "rejected"
    sess.add(album)
    sess.commit()
    return {"status": "ok"}

@app.post("/api/batch_approve")
def batch_approve(album_ids: List[int], mbid: Optional[str] = None, source: Optional[str] = "", quality: Optional[str] = "", playlist: Optional[str] = ""):
    sess = db.get_session(DB_PATH)
    updated = []
    for aid in album_ids:
        a = sess.query(db.Album).filter(db.Album.id == aid).first()
        if not a:
            continue
        a.status = "approved"
        if mbid:
            a.selected_mbid = mbid
        a.custom = json.dumps({"source": source, "quality": quality, "playlist": playlist})
        sess.add(a)
        updated.append(aid)
    sess.commit()
    return {"updated": updated}

@app.get("/api/playlist/export/{playlist_name}")
def export_playlist(playlist_name: str):
    sess = db.get_session(DB_PATH)
    rows = sess.query(db.Album).filter(db.Album.status == "approved").all()
    lines = []
    for a in rows:
        c = json.loads(a.custom or "{}")
        if c.get("playlist") == playlist_name:
            for root, _, files in os.walk(a.path):
                for f in files:
                    if f.lower().endswith((".mp3", ".flac", ".m4a", ".ogg")):
                        lines.append(os.path.join(root, f))
    if not lines:
        raise HTTPException(status_code=404, detail="No items for playlist")
    tmp = f"/tmp/{playlist_name}.m3u"
    with open(tmp, "w") as fh:
        fh.write("\n".join(lines))
    return FileResponse(tmp, media_type="audio/x-mpegurl", filename=f"{playlist_name}.m3u")
