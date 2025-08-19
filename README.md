Beets Staging Import - Prototype
================================

This prototype provides:

- A Beets plugin that scans a downloads folder for albums and stores candidate matches in a lightweight SQLite DB.
- A FastAPI web app that reads the DB and provides a small web UI to review, approve, and finalize staged albums.

Quick start (development):

1. Install dependencies (recommended inside the Beets container or a virtualenv):

```bash
pip install -r requirements.txt
```

2. Copy the plugin into your Beets plugins directory or add it to the Beets config under `plugins`.

3. Run the staging scan (example):

```bash
python -m beets_staging.staging_scan /path/to/downloads
```

Or, if the plugin is installed in Beets, run:

```bash
beet staging /path/to/downloads
```

4. Start the web app (inside the same environment where the Beets `beet` command is available):

```bash
uvicorn beets_staging.web_app.app:app --host 0.0.0.0 --port 8337
```

5. Open http://localhost:8337/review to review pending albums.

Notes:
- This is a prototype. The `staging` command is implemented as a subcommand (`beet staging`) rather than a flag on `beet import` for simplicity. Integrating with the `import` command is possible but would require deeper changes.
- Finalization runs the `beet import --id <mbid> <folder>` command. Adjust the command in `web_app/app.py` if your Beets CLI requires different flags.
