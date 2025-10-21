from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from db.connection import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    password = Column(String)
    
    # Relationship to saved queries
    saved_queries = relationship("SavedQuery", back_populates="user", cascade="all, delete-orphan")
    # Relationship to database credentials
    db_credentials = relationship("DatabaseCredential", back_populates="user", cascade="all, delete-orphan")
    # Relationship to scheduled queries
    scheduled_queries = relationship("ScheduledQuery", back_populates="user", cascade="all, delete-orphan")
    # Relationship to query history
    query_history = relationship("QueryHistory", back_populates="user", cascade="all, delete-orphan")

class SavedQuery(Base):
    __tablename__ = "saved_queries"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query_name = Column(String, nullable=False)
    query_text = Column(Text, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", back_populates="saved_queries")

class DatabaseCredential(Base):
    __tablename__ = "database_credentials"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    db_type = Column(String, nullable=False)  # 'mysql' or 'postgresql'
    host = Column(String, nullable=False)
    port = Column(String)  # Port number (optional)
    username = Column(String, nullable=False)
    password = Column(String)  # Can be empty/null
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", back_populates="db_credentials")

class ScheduledQuery(Base):
    __tablename__ = "scheduled_queries"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query_name = Column(String, nullable=False)
    query_text = Column(Text, nullable=False)
    description = Column(Text)
    
    # Scheduling details
    schedule_type = Column(String, nullable=False)  # 'once', 'interval', 'cron'
    schedule_value = Column(String, nullable=False)  # JSON string with schedule details
    is_recurring = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Database connection details (stored for scheduled execution)
    db_type = Column(String, nullable=False)
    db_host = Column(String, nullable=False)
    db_username = Column(String, nullable=False)
    db_password = Column(String)
    database_name = Column(String, nullable=False)
    
    # Email notification settings
    send_email = Column(Boolean, default=False)
    email_to = Column(String)  # Recipient email address
    email_subject = Column(String)  # Email subject
    email_body = Column(Text)  # Email body
    attach_csv = Column(Boolean, default=False)  # Whether to attach CSV output
    
    # Job tracking
    job_id = Column(String)  # APScheduler job ID
    last_run = Column(DateTime)
    next_run = Column(DateTime)
    run_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", back_populates="scheduled_queries")

class QueryHistory(Base):
    __tablename__ = "query_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    query_text = Column(Text, nullable=False)
    query_type = Column(String)  # 'SELECT', 'INSERT', 'UPDATE', 'DELETE', etc.
    database_name = Column(String)
    db_type = Column(String)  # 'mysql' or 'postgresql'
    execution_time = Column(DateTime, default=datetime.utcnow)
    execution_duration = Column(String)  # How long the query took
    row_count = Column(Integer)  # Number of rows affected/returned
    success = Column(Boolean, default=True)
    error_message = Column(Text)  # Error message if query failed
    
    # Relationship to user
    user = relationship("User", back_populates="query_history")
