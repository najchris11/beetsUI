import os
from beets_staging import db

TEST_DB = '/tmp/beets_staging_test.db'


def test_db_init_and_insert():
    if os.path.exists(TEST_DB):
        os.unlink(TEST_DB)
    db.init_db(TEST_DB)
    sess = db.get_session(TEST_DB)
    a = db.Album(title='Test Album', artist='Test Artist', path='/tmp/test')
    sess.add(a)
    sess.commit()
    row = sess.query(db.Album).filter(db.Album.title == 'Test Album').first()
    assert row is not None
    assert row.artist == 'Test Artist'
import os
from beets_staging import db

TEST_DB = '/tmp/beets_staging_test.db'


def test_db_init_and_insert():
    if os.path.exists(TEST_DB):
        os.unlink(TEST_DB)
    db.init_db(TEST_DB)
    sess = db.get_session(TEST_DB)
    a = db.Album(title='Test Album', artist='Test Artist', path='/tmp/test')
    sess.add(a)
    sess.commit()
    row = sess.query(db.Album).filter(db.Album.title == 'Test Album').first()
    assert row is not None
    assert row.artist == 'Test Artist'
