import os
import json
from sqlalchemy import (
    create_engine, Column, Integer, String, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()

DEFAULT_PATH = os.path.expanduser("~/.config/beets/staging.db")

def get_engine(db_path=None):
    if db_path is None:
        db_path = DEFAULT_PATH
    dirp = os.path.dirname(db_path)
    os.makedirs(dirp, exist_ok=True)
    return create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

class Album(Base):
    __tablename__ = "albums"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    artist = Column(String)
    path = Column(String)
    status = Column(String, default="pending")
    selected_mbid = Column(String, nullable=True)
    custom = Column(Text, default="{}")

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True)
    album_id = Column(Integer)
    mbid = Column(String)
    title = Column(String)
    artist = Column(String)
    year = Column(String)
    cover_art = Column(String)
    score = Column(String)

def init_db(db_path=None):
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine

def get_session(db_path=None):
    engine = get_engine(db_path)
    Session = sessionmaker(bind=engine)
    return Session()
