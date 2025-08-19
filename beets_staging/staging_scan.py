"""
Standalone scanner: scans a directory for subfolders (albums),
runs concurrent MusicBrainz searches and writes rows to the SQLite DB.
"""
import asyncio
import os
import sys
import aiohttp
import argparse
import json
from pathlib import Path
from beets_staging import db

MUSICBRAINZ_SEARCH_URL = "https://musicbrainz.org/ws/2/release/?fmt=json&query="

async def fetch_mb(session, query):
    url = MUSICBRAINZ_SEARCH_URL + aiohttp.helpers.quote(query)
    async with session.get(url, headers={"User-Agent": "beets-staging/0.1 (example)"}) as r:
        return await r.json()

async def search_release(session, title, artist):
    q = f'release:"{title}" AND artist:"{artist}"'
    try:
        j = await fetch_mb(session, q)
        results = []
        for rel in j.get("releases", [])[:5]:
            mbid = rel.get("id")
            title = rel.get("title")
            artist_credit = ", ".join([a["name"] for a in rel.get("artist-credit", [])]) if rel.get("artist-credit") else ""
            year = rel.get("date", "")[:4]
            cover = f"https://coverartarchive.org/release/{mbid}/front-250" if mbid else ""
            results.append({
                "mbid": mbid,
                "title": title,
                "artist": artist_credit,
                "year": year,
                "cover": cover,
            })
        return results
    except Exception as e:
        print("MB fetch error", e)
        return []

async def process_folder(session, folder, sess):
    # infer album title and artist from folder name like "Artist - Album"
    name = os.path.basename(folder)
    if " - " in name:
        artist, title = [p.strip() for p in name.split(" - ", 1)]
    else:
        # fallback: try parent folder as artist
        parent = os.path.basename(os.path.dirname(folder))
        artist = parent if parent else ""
        title = name
    album = db.Album(title=title, artist=artist, path=folder, status="pending")
    sess.add(album)
    sess.commit()
    candidates = await search_release(session, title, artist)
    for cand in candidates:
        c = db.Candidate(album_id=album.id,
                         mbid=cand["mbid"],
                         title=cand["title"],
                         artist=cand["artist"],
                         year=cand["year"],
                         cover_art=cand["cover"],
                         score="")
        sess.add(c)
    sess.commit()
    print(f"Scanned {folder}: {len(candidates)} candidates")

async def scan_downloads(root, db_path=None):
    sess = db.get_session(db_path)
    engine = db.get_engine(db_path)
    db.init_db(db_path)
    folders = [str(p) for p in Path(root).iterdir() if p.is_dir()]
    async with aiohttp.ClientSession() as session:
        tasks = [process_folder(session, f, sess) for f in folders]
        await asyncio.gather(*tasks)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("downloads", help="Folder containing album subfolders")
    parser.add_argument("--db", help="Path to staging DB file", default=None)
    args = parser.parse_args()
    asyncio.run(scan_downloads(args.downloads, args.db))

if __name__ == "__main__":
    main()
