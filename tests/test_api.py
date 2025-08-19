import os
import sys
from fastapi.testclient import TestClient

# Ensure repo root is on sys.path so tests can import beets_staging
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

TEST_DB = '/tmp/beets_staging_test_api.db'

# Set the DB env before importing app so the app uses the test DB path
os.environ['BEETS_STAGING_DB'] = TEST_DB

from beets_staging import db
from beets_staging.web_app.app import app


def setup_module(module):
    if os.path.exists(TEST_DB):
        os.unlink(TEST_DB)
    db.init_db(TEST_DB)
    # set env var used by app before the app module initializes DB path
    os.environ['BEETS_STAGING_DB'] = TEST_DB


def test_pending_empty():
    client = TestClient(app)
    r = client.get('/api/pending')
    assert r.status_code == 200
    assert isinstance(r.json(), list)
import os
import sys
from fastapi.testclient import TestClient

# Ensure repo root is on sys.path so tests can import beets_staging
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

TEST_DB = '/tmp/beets_staging_test_api.db'

# Set the DB env before importing app so the app uses the test DB path
os.environ['BEETS_STAGING_DB'] = TEST_DB

from beets_staging import db
from beets_staging.web_app.app import app

TEST_DB = '/tmp/beets_staging_test_api.db'


def setup_module(module):
    if os.path.exists(TEST_DB):
        os.unlink(TEST_DB)
    db.init_db(TEST_DB)
    # set env var used by app before the app module initializes DB path
    os.environ['BEETS_STAGING_DB'] = TEST_DB


def test_pending_empty():
    client = TestClient(app)
    r = client.get('/api/pending')
    assert r.status_code == 200
    assert isinstance(r.json(), list)
