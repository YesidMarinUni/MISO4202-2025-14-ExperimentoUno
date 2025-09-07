from sqlalchemy import create_engine, Column, String, Integer, DateTime
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

DATABASE_URL = 'sqlite:///dbapp.sqlite'
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ItemResponse(Base):
    __tablename__ = 'item_responses'
    id = Column(Integer, primary_key=True, autoincrement=True)
    itemId = Column(String(50), index=True)
    licenceNumber = Column(String(50))
    status = Column(String(20))
    response_time = Column(DateTime, default=datetime.now)


class Item(Base):
    __tablename__ = 'items'
    id = Column(String(50), primary_key=True)
    licenceNumber = Column(String(50))
    status = Column(String(20))
    item_start_time = Column(DateTime, default=datetime.now)
    item_end_time = Column(DateTime, nullable=True)


class ItemSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Item
        load_instance = True


Base.metadata.create_all(bind=engine)
