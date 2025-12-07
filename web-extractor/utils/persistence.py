'''
Persistence helpers: SQLite using SQLAlchemy and a lightweight JSONL audit log.
'''
from sqlalchemy import create_engine, Column, Integer, String, JSON, Boolean, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime
import json
from pathlib import Path

Base = declarative_base()

class SiteRecord(Base):
    __tablename__ = 'sites'
    id = Column(Integer, primary_key=True)
    url = Column(String, unique=True, index=True)
    discovered_from = Column(String)
    status = Column(String, default='pending')
    meta_data = Column(JSON)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow)

class RunState:
    def __init__(self, path='./state.db'):
        self.engine = create_engine(f'sqlite:///{path}', connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def add_site(self, url, discovered_from=None, meta_data=None):
        s = self.Session()
        rec = s.query(SiteRecord).filter_by(url=url).first()
        if not rec:
            rec = SiteRecord(url=url, discovered_from=discovered_from or '', meta_data=meta_data or {})
            s.add(rec)
            s.commit()
        s.close()

    def update_status(self, url, status, meta_data_patch=None):
        s = self.Session()
        rec = s.query(SiteRecord).filter_by(url=url).first()
        if rec:
            rec.status = status
            if meta_data_patch:
                rec.meta_data = {**(rec.meta_data or {}), **meta_data_patch}
            rec.last_updated = datetime.datetime.utcnow()
            s.commit()
        s.close()
