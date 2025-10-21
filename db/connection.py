from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from fastapi import APIRouter, Form, Request, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, StreamingResponse
import pandas as pd
import json
import io
from datetime import datetime

Base = declarative_base()
templates = Jinja2Templates(directory="templates")
router = APIRouter()

import os
from config import MYSQL_HOST, MYSQL_PORT, MYSQL_USERNAME, MYSQL_PASSWORD, POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USERNAME, POSTGRES_PASSWORD, SQLSERVER_HOST, SQLSERVER_PORT, SQLSERVER_USERNAME, SQLSERVER_PASSWORD, SQLSERVER_DATABASE, DATABASE_URL

# Use PostgreSQL for application database
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/dashboard")
def dashboard_page(request: Request):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    # Get success message if it exists
    success_message = request.session.pop("success_message", None)
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "success_message": success_message
    })

@router.get("/check_connection")
def check_connection(request: Request):
    """Check if user is already connected to a database"""
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return {"connected": False}
    
    # Check if user has connection info
    if "connection_url" not in request.session or "database" not in request.session:
        return {"connected": False}
    
    return {
        "connected": True,
        "db_type": request.session.get("db_type"),
        "database": request.session.get("database"),
        "host": request.session.get("db_host")
    }

@router.post("/connect")
def connect_to_db(
    request: Request, 
    host: str = Form(...), 
    port: str = Form(""),
    user: str = Form(...), 
    password: str = Form(""),
    db_type: str = Form(...),
    save_credentials: str = Form(""),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        # Build connection URL with optional password and port
        # Add port to host if specified
        host_with_port = host
        if port and port.strip():
            host_with_port = f"{host}:{port}"
        
        if password:
            # With password
            if db_type == "mysql":
                url = f"mysql+mysqlconnector://{user}:{password}@{host_with_port}"
            else:
                url = f"postgresql+psycopg2://{user}:{password}@{host_with_port}"
        else:
            # Without password
            if db_type == "mysql":
                url = f"mysql+mysqlconnector://{user}@{host_with_port}"
            else:
                url = f"postgresql+psycopg2://{user}@{host_with_port}"
        
        # Store connection info in session
        request.session["db_type"] = db_type
        request.session["db_host"] = host
        request.session["db_port"] = port
        request.session["db_user"] = user
        request.session["db_password"] = password
        request.session["db_url"] = url
        
        # Save credentials if requested
        if save_credentials:
            from auth.models import DatabaseCredential
            
            # Check if credentials already exist for this user and db_type
            existing_cred = db.query(DatabaseCredential).filter(
                DatabaseCredential.user_id == request.session["user_id"],
                DatabaseCredential.db_type == db_type
            ).first()
            
            if existing_cred:
                # Update existing credentials
                existing_cred.host = host
                existing_cred.port = port
                existing_cred.username = user
                existing_cred.password = password
            else:
                # Create new credentials
                new_cred = DatabaseCredential(
                    user_id=request.session["user_id"],
                    db_type=db_type,
                    host=host,
                    port=port,
                    username=user,
                    password=password
                )
                db.add(new_cred)
            
            db.commit()
        
        # Create engine and fetch databases
        db_engine = create_engine(url)
        
        if db_type == "postgresql":
            databases = pd.read_sql("SELECT datname FROM pg_database WHERE datistemplate = false", db_engine)
        else:
            databases = pd.read_sql("SHOW DATABASES", db_engine)
        
        db_engine.dispose()
        
        return templates.TemplateResponse("select_database.html", {
            "request": request, 
            "databases": databases.to_dict(orient='records'),
            "db_type": db_type,
            "host": host
        })
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, 
            "error": f"Connection failed: {str(e)}"
        })

@router.post("/connect_static")
def connect_static(request: Request, db_type: str = Form(...)):
    """Connect using static credentials from config"""
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return {"success": False, "message": "Not logged in"}
    
    try:
        # Get static credentials based on database type
        if db_type == "mysql":
            host = MYSQL_HOST
            port = MYSQL_PORT
            username = MYSQL_USERNAME
            password = MYSQL_PASSWORD
        elif db_type == "postgresql":
            host = POSTGRES_HOST
            port = POSTGRES_PORT
            username = POSTGRES_USERNAME
            password = POSTGRES_PASSWORD
        elif db_type == "sqlserver":
            host = SQLSERVER_HOST
            port = SQLSERVER_PORT
            username = SQLSERVER_USERNAME
            password = SQLSERVER_PASSWORD
        else:
            return {"success": False, "message": "Invalid database type"}
        
        # Build connection URL
        host_with_port = f"{host}:{port}" if port else host
        
        if password and password.strip():
            if db_type == "mysql":
                url = f"mysql+mysqlconnector://{username}:{password}@{host_with_port}"
            elif db_type == "postgresql":
                url = f"postgresql+psycopg2://{username}:{password}@{host_with_port}"
            elif db_type == "sqlserver":
                url = f"mssql+pyodbc://{username}:{password}@{host_with_port}/{SQLSERVER_DATABASE}?driver=ODBC+Driver+17+for+SQL+Server"
        else:
            if db_type == "mysql":
                url = f"mysql+mysqlconnector://{username}@{host_with_port}"
            elif db_type == "postgresql":
                url = f"postgresql+psycopg2://{username}@{host_with_port}"
            elif db_type == "sqlserver":
                url = f"mssql+pyodbc://{username}@{host_with_port}/{SQLSERVER_DATABASE}?driver=ODBC+Driver+17+for+SQL+Server"
        
        # Debug: Print connection details (without password)
        print(f"Connecting to {db_type}: {host}:{port} as {username}")
        print(f"Connection URL: {url}")
            
        # Test connection
        engine = create_engine(url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        # Store connection info in session
        request.session.update({
            "db_type": db_type,
            "db_host": host,
            "db_port": port,
            "db_username": username,
            "db_password": password,
            "connection_url": url
        })
        
        return {"success": True, "message": f"Connected to {db_type.upper()}"}
        
    except Exception as e:
        return {"success": False, "message": f"Connection failed: {str(e)}"}

@router.get("/get_databases")
def get_databases(request: Request):
    """Get list of databases from connected server"""
    # Check if user is logged in and has connection info
    if "user_email" not in request.session or "connection_url" not in request.session:
        return {"success": False, "message": "Not connected"}
    
    try:
        engine = create_engine(request.session["connection_url"])
        with engine.connect() as conn:
            if request.session["db_type"] == "mysql":
                result = conn.execute(text("SHOW DATABASES"))
                databases = [row[0] for row in result if row[0] not in ['information_schema', 'performance_schema', 'mysql', 'sys']]
            else:  # postgresql
                result = conn.execute(text("SELECT datname FROM pg_database WHERE datistemplate = false"))
                databases = [row[0] for row in result]
        
        return {"success": True, "databases": databases}
        
    except Exception as e:
        return {"success": False, "message": f"Error getting databases: {str(e)}"}

@router.post("/set_database")
def set_database(request: Request, database: str = Form(...)):
    """Set the current database in session"""
    # Check if user is logged in
    if "user_email" not in request.session:
        return {"success": False, "message": "Not logged in"}
    
    try:
        # Update connection URL with database
        base_url = request.session["connection_url"]
        if request.session["db_type"] == "mysql":
            new_url = f"{base_url}/{database}"
        else:  # postgresql
            new_url = f"{base_url}/{database}"
        
        # Test connection to specific database
        engine = create_engine(new_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        
        # Store database info in session
        request.session.update({
            "database_name": database,
            "database": database,  # Also store as 'database' for compatibility
            "connection_url": new_url
        })
        
        return {"success": True, "message": f"Connected to database: {database}"}
        
    except Exception as e:
        return {"success": False, "message": f"Error connecting to database: {str(e)}"}

@router.get("/change_database")
def change_database_page(request: Request):
    # Check if user is logged in and has connection info
    if "user_email" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    if "db_url" not in request.session:
        return RedirectResponse("/db/dashboard", status_code=303)
    
    try:
        # Reconnect and fetch databases using stored connection info
        db_engine = create_engine(request.session["db_url"])
        
        if request.session["db_type"] == "postgresql":
            databases = pd.read_sql("SELECT datname FROM pg_database WHERE datistemplate = false", db_engine)
        else:
            databases = pd.read_sql("SHOW DATABASES", db_engine)
        
        db_engine.dispose()
        
        return templates.TemplateResponse("select_database.html", {
            "request": request, 
            "databases": databases.to_dict(orient='records'),
            "db_type": request.session.get("db_type"),
            "host": request.session.get("db_host"),
            "current_database": request.session.get("database")
        })
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, 
            "error": f"Failed to retrieve databases: {str(e)}"
        })

@router.post("/select_database")
def select_database(
    request: Request,
    database: str = Form(...)
):
    # Check if user is logged in and has connection info
    if "user_email" not in request.session or "db_url" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        # Store selected database in session
        request.session["database"] = database
        
        # Update the connection URL with the selected database
        base_url = request.session["db_url"]
        full_url = f"{base_url}/{database}"
        request.session["connection_url"] = full_url
        
        # Redirect to query page
        return RedirectResponse("/db/query", status_code=303)
    except Exception as e:
        return templates.TemplateResponse("select_database.html", {
            "request": request,
            "error": f"Failed to select database: {str(e)}",
            "db_type": request.session.get("db_type"),
            "host": request.session.get("db_host"),
            "databases": []
        })

@router.get("/query")
def query_page(request: Request):
    # Redirect to the new dashboard
    return RedirectResponse("/db/dashboard", status_code=303)

@router.post("/execute_query")
def execute_query(
    request: Request,
    query: str = Form(...)
):
    # Check if user is logged in and has database connection
    if "user_email" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    if "connection_url" not in request.session:
        return RedirectResponse("/db/dashboard", status_code=303)
    
    start_time = datetime.now()
    
    try:
        # Create engine with the connection URL
        db_engine = create_engine(request.session["connection_url"])
        
        # Execute the query
        with db_engine.connect() as connection:
            result = connection.execute(text(query))
            
            # Check if query returns data (SELECT queries)
            if result.returns_rows:
                rows = result.fetchall()
                columns = list(result.keys())
                data = [list(row) for row in rows]
                
                query_result = {
                    "success": True,
                    "data": data,
                    "columns": columns,
                    "row_count": len(rows)
                }
            else:
                # For INSERT, UPDATE, DELETE queries
                connection.commit()
                query_result = {
                    "success": True,
                    "data": None,
                    "columns": [],
                    "row_count": result.rowcount
                }
        
        db_engine.dispose()
        
        # Calculate execution duration
        execution_duration = str(datetime.now() - start_time)
        
        # Save query to history
        try:
            from auth.models import QueryHistory
            db = SessionLocal()
            
            # Determine query type
            query_type = query.strip().upper().split()[0] if query.strip() else "UNKNOWN"
            
            query_history = QueryHistory(
                user_id=request.session["user_id"],
                query_text=query,
                query_type=query_type,
                database_name=request.session.get("database"),
                db_type=request.session.get("db_type"),
                execution_duration=execution_duration,
                row_count=query_result["row_count"],
                success=True
            )
            
            db.add(query_history)
            db.commit()
            db.close()
            
        except Exception as e:
            # Don't fail the main query if history saving fails
            print(f"Failed to save query history: {e}")
        
        return query_result
    except Exception as e:
        # Calculate execution duration even for failed queries
        execution_duration = str(datetime.now() - start_time)
        
        # Save failed query to history
        try:
            from auth.models import QueryHistory
            db = SessionLocal()
            
            # Determine query type
            query_type = query.strip().upper().split()[0] if query.strip() else "UNKNOWN"
            
            query_history = QueryHistory(
                user_id=request.session["user_id"],
                query_text=query,
                query_type=query_type,
                database_name=request.session.get("database"),
                db_type=request.session.get("db_type"),
                execution_duration=execution_duration,
                row_count=0,
                success=False,
                error_message=str(e)
            )
            
            db.add(query_history)
            db.commit()
            db.close()
            
        except Exception as history_error:
            # Don't fail the main query if history saving fails
            print(f"Failed to save query history: {history_error}")
        
        return {
            "success": False,
            "message": str(e),
            "data": None,
            "columns": [],
            "row_count": 0
        }

@router.post("/export_csv")
def export_csv(
    request: Request,
    query: str = Form(...)
):
    # Check if user is logged in and has database connection
    if "user_email" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    if "connection_url" not in request.session:
        return RedirectResponse("/db/dashboard", status_code=303)
    
    try:
        # Create engine with the full database URL
        db_engine = create_engine(request.session["connection_url"])
        
        # Execute the query
        with db_engine.connect() as connection:
            result = connection.execute(text(query))
            
            # Check if query returns data (SELECT queries)
            if result.returns_rows:
                rows = result.fetchall()
                columns = list(result.keys())
                data = [list(row) for row in rows]
                
                # Create DataFrame
                df = pd.DataFrame(data, columns=columns)
                
                # Create CSV in memory
                csv_buffer = io.StringIO()
                df.to_csv(csv_buffer, index=False)
                csv_content = csv_buffer.getvalue()
                csv_buffer.close()
                
                # Generate filename with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"query_results_{timestamp}.csv"
                
                # Return CSV as downloadable file
                return StreamingResponse(
                    io.BytesIO(csv_content.encode('utf-8')),
                    media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"}
                )
            else:
                # For non-SELECT queries, return error
                return templates.TemplateResponse("query.html", {
                    "request": request,
                    "db_type": request.session.get("db_type"),
                    "host": request.session.get("db_host"),
                    "database": request.session.get("database"),
                    "query": query,
                    "result": {
                        "success": False,
                        "error": "Export is only available for SELECT queries that return data"
                    }
                })
        
        db_engine.dispose()
        
    except Exception as e:
        return templates.TemplateResponse("query.html", {
            "request": request,
            "db_type": request.session.get("db_type"),
            "host": request.session.get("db_host"),
            "database": request.session.get("database"),
            "query": query,
            "result": {
                "success": False,
                "error": str(e)
            }
        })

@router.get("/query_history")
def query_history(request: Request, db: SessionLocal = Depends(get_db)):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import QueryHistory
        
        # Get user's query history, ordered by most recent first
        history = db.query(QueryHistory).filter(
            QueryHistory.user_id == request.session["user_id"]
        ).order_by(QueryHistory.execution_time.desc()).limit(100).all()
        
        return templates.TemplateResponse("query_history.html", {
            "request": request,
            "query_history": history
        })
    except Exception as e:
        return templates.TemplateResponse("query_history.html", {
            "request": request,
            "query_history": [],
            "error": f"Failed to load query history: {str(e)}"
        })

# Saved Queries Routes
@router.post("/save_query")
def save_query(
    request: Request,
    query_name: str = Form(...),
    query_text: str = Form(...),
    description: str = Form(""),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import SavedQuery
        
        # Create new saved query
        new_query = SavedQuery(
            user_id=request.session["user_id"],
            query_name=query_name,
            query_text=query_text,
            description=description if description else None
        )
        
        db.add(new_query)
        db.commit()
        
        # Return JSON response for AJAX call
        return {"success": True, "message": f"Query '{query_name}' saved successfully!"}
    except Exception as e:
        return {"success": False, "message": f"Failed to save query: {str(e)}"}

@router.get("/saved_queries")
def saved_queries_page(request: Request):
    # Redirect to query management since we have unified management now
    return RedirectResponse("/db/query_management", status_code=303)

@router.get("/query_management")
def query_management_page(
    request: Request,
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import SavedQuery, ScheduledQuery
        
        # Get all saved queries for this user
        saved_queries = db.query(SavedQuery).filter(
            SavedQuery.user_id == request.session["user_id"]
        ).order_by(SavedQuery.created_at.desc()).all()
        
        # Get all scheduled queries for this user
        scheduled_queries = db.query(ScheduledQuery).filter(
            ScheduledQuery.user_id == request.session["user_id"]
        ).order_by(ScheduledQuery.created_at.desc()).all()
        
        # Get success message if it exists
        success_message = request.session.pop("success_message", None)
        
        return templates.TemplateResponse("query_management.html", {
            "request": request,
            "saved_queries": saved_queries,
            "scheduled_queries": scheduled_queries,
            "success_message": success_message
        })
    except Exception as e:
        return templates.TemplateResponse("query_management.html", {
            "request": request,
            "saved_queries": [],
            "scheduled_queries": [],
            "error": f"Failed to load queries: {str(e)}"
        })

@router.post("/load_query")
def load_query(
    request: Request,
    query_id: int = Form(...),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    # Check if database connection exists
    if "connection_url" not in request.session:
        request.session["error_message"] = "Please connect to a database first"
        return RedirectResponse("/db/dashboard", status_code=303)
    
    try:
        from auth.models import SavedQuery
        
        # Get the saved query
        saved_query = db.query(SavedQuery).filter(
            SavedQuery.id == query_id,
            SavedQuery.user_id == request.session["user_id"]
        ).first()
        
        if not saved_query:
            return RedirectResponse("/db/saved_queries", status_code=303)
        
        # Execute the query
        db_engine = create_engine(request.session["connection_url"])
        
        with db_engine.connect() as connection:
            result = connection.execute(text(saved_query.query_text))
            
            if result.returns_rows:
                rows = result.fetchall()
                columns = list(result.keys())
                data = [list(row) for row in rows]
                
                query_result = {
                    "success": True,
                    "data": data,
                    "columns": columns,
                    "row_count": len(rows)
                }
            else:
                connection.commit()
                query_result = {
                    "success": True,
                    "data": None,
                    "columns": [],
                    "row_count": result.rowcount
                }
            
        db_engine.dispose()
        
        # Redirect to dashboard with query pre-filled
        return RedirectResponse(f"/db/dashboard?query={saved_query.query_text}", status_code=303)
    except Exception as e:
        # Redirect to dashboard with error message
        request.session["error"] = f"Failed to execute query: {str(e)}"
        query_text = saved_query.query_text if 'saved_query' in locals() else ""
        return RedirectResponse(f"/db/dashboard?query={query_text}", status_code=303)

@router.post("/delete_query")
def delete_query(
    request: Request,
    query_id: int = Form(...),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import SavedQuery
        
        # Get and delete the saved query
        saved_query = db.query(SavedQuery).filter(
            SavedQuery.id == query_id,
            SavedQuery.user_id == request.session["user_id"]
        ).first()
        
        if saved_query:
            db.delete(saved_query)
            db.commit()
            request.session["success_message"] = "Query deleted successfully!"
        
        return RedirectResponse("/db/saved_queries", status_code=303)
    except Exception as e:
        return RedirectResponse("/db/saved_queries", status_code=303)

# Credential Management Routes
@router.get("/manage_credentials")
def manage_credentials_page(request: Request):
    # Redirect to dashboard since we use static credentials now
    return RedirectResponse("/db/dashboard", status_code=303)

@router.post("/save_credentials")
def save_credentials(request: Request):
    # Redirect to dashboard since we use static credentials now
    return RedirectResponse("/db/dashboard", status_code=303)

@router.post("/delete_credentials")
def delete_credentials(request: Request):
    # Redirect to dashboard since we use static credentials now
    return RedirectResponse("/db/dashboard", status_code=303)

# Scheduled Queries Routes
@router.post("/schedule_query")
def schedule_query(
    request: Request,
    query_name: str = Form(...),
    query_text: str = Form(...),
    description: str = Form(""),
    schedule_type: str = Form(...),
    run_date: str = Form(""),
    interval_value: int = Form(0),
    interval_unit: str = Form(""),
    cron_minute: str = Form(""),
    cron_hour: str = Form(""),
    cron_day: str = Form(""),
    cron_month: str = Form(""),
    cron_day_of_week: str = Form(""),
    send_email: str = Form(""),
    email_to: str = Form(""),
    email_subject: str = Form(""),
    email_body: str = Form(""),
    attach_csv: str = Form(""),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in and has database connection
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    if "connection_url" not in request.session:
        request.session["error_message"] = "Please connect to a database first"
        return RedirectResponse("/db/dashboard", status_code=303)
    
    try:
        from auth.models import ScheduledQuery
        from scheduler_service import create_scheduler_trigger, execute_scheduled_query
        import json
        from datetime import datetime
        
        # Build schedule value based on type
        schedule_value = {}
        is_recurring = False
        
        if schedule_type == "once":
            schedule_value = {"run_date": run_date}
        elif schedule_type == "interval":
            schedule_value = {interval_unit: interval_value}
            is_recurring = True
        elif schedule_type == "cron":
            schedule_value = {
                "minute": cron_minute,
                "hour": cron_hour,
                "day": cron_day,
                "month": cron_month,
                "day_of_week": cron_day_of_week
            }
            is_recurring = True
        
        # Create scheduled query record
        scheduled_query = ScheduledQuery(
            user_id=request.session["user_id"],
            query_name=query_name,
            query_text=query_text,
            description=description if description else None,
            schedule_type=schedule_type,
            schedule_value=json.dumps(schedule_value),
            is_recurring=is_recurring,
            is_active=True,
            db_type=request.session.get("db_type"),
            db_host=request.session.get("db_host"),
            db_username=request.session.get("db_user"),
            db_password=request.session.get("db_password"),
            database_name=request.session.get("database"),
            # Email settings
            send_email=bool(send_email),
            email_to=email_to if send_email else None,
            email_subject=email_subject if send_email else None,
            email_body=email_body if send_email else None,
            attach_csv=bool(attach_csv) if send_email else False
        )
        
        db.add(scheduled_query)
        db.commit()
        
        # Create scheduler trigger and add job
        trigger = create_scheduler_trigger(schedule_type, json.dumps(schedule_value))
        
        # Get scheduler from app state
        from main import app
        scheduler = app.state.scheduler
        
        job_id = f"scheduled_query_{scheduled_query.id}"
        job = scheduler.add_job(
            execute_scheduled_query,
            trigger=trigger,
            args=[scheduled_query.id],
            id=job_id,
            replace_existing=True
        )
        
        # Update scheduled query with job info
        scheduled_query.job_id = job_id
        scheduled_query.next_run = job.next_run_time
        db.commit()
        
        request.session["success_message"] = f"Query '{query_name}' scheduled successfully!"
        return RedirectResponse("/db/scheduled_queries", status_code=303)
        
    except Exception as e:
        return templates.TemplateResponse("query.html", {
            "request": request,
            "db_type": request.session.get("db_type"),
            "host": request.session.get("db_host"),
            "database": request.session.get("database"),
            "error": f"Failed to schedule query: {str(e)}"
        })

@router.get("/scheduled_queries")
def scheduled_queries_page(request: Request):
    # Redirect to query management since we have unified management now
    return RedirectResponse("/db/query_management", status_code=303)

@router.post("/stop_scheduled_query")
def stop_scheduled_query(
    request: Request,
    query_id: int = Form(...),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import ScheduledQuery
        
        # Get the scheduled query
        scheduled_query = db.query(ScheduledQuery).filter(
            ScheduledQuery.id == query_id,
            ScheduledQuery.user_id == request.session["user_id"]
        ).first()
        
        if scheduled_query and scheduled_query.job_id:
            # Remove job from scheduler
            from main import app
            scheduler = app.state.scheduler
            
            try:
                scheduler.remove_job(scheduled_query.job_id)
            except:
                pass  # Job might not exist
            
            # Update scheduled query
            scheduled_query.is_active = False
            scheduled_query.job_id = None
            scheduled_query.next_run = None
            db.commit()
            
            request.session["success_message"] = f"Scheduled query '{scheduled_query.query_name}' stopped successfully!"
        
        return RedirectResponse("/db/query_management", status_code=303)
    except Exception as e:
        return RedirectResponse("/db/query_management", status_code=303)

@router.post("/start_scheduled_query")
def start_scheduled_query(
    request: Request,
    query_id: int = Form(...),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import ScheduledQuery
        from scheduler_service import create_scheduler_trigger, execute_scheduled_query
        import json
        
        # Get the scheduled query
        scheduled_query = db.query(ScheduledQuery).filter(
            ScheduledQuery.id == query_id,
            ScheduledQuery.user_id == request.session["user_id"]
        ).first()
        
        if scheduled_query:
            # Create scheduler trigger and add job
            trigger = create_scheduler_trigger(scheduled_query.schedule_type, scheduled_query.schedule_value)
            
            # Get scheduler from app state
            from main import app
            scheduler = app.state.scheduler
            
            job_id = f"scheduled_query_{scheduled_query.id}"
            job = scheduler.add_job(
                execute_scheduled_query,
                trigger=trigger,
                args=[scheduled_query.id],
                id=job_id,
                replace_existing=True
            )
            
            # Update scheduled query
            scheduled_query.is_active = True
            scheduled_query.job_id = job_id
            scheduled_query.next_run = job.next_run_time
            db.commit()
            
            request.session["success_message"] = f"Scheduled query '{scheduled_query.query_name}' started successfully!"
        
        return RedirectResponse("/db/query_management", status_code=303)
    except Exception as e:
        return RedirectResponse("/db/query_management", status_code=303)

@router.post("/delete_scheduled_query")
def delete_scheduled_query(
    request: Request,
    query_id: int = Form(...),
    db: SessionLocal = Depends(get_db)
):
    # Check if user is logged in
    if "user_email" not in request.session or "user_id" not in request.session:
        return RedirectResponse("/auth/login", status_code=303)
    
    try:
        from auth.models import ScheduledQuery
        
        # Get the scheduled query
        scheduled_query = db.query(ScheduledQuery).filter(
            ScheduledQuery.id == query_id,
            ScheduledQuery.user_id == request.session["user_id"]
        ).first()
        
        if scheduled_query:
            # Remove job from scheduler if it exists
            if scheduled_query.job_id:
                from main import app
                scheduler = app.state.scheduler
                
                try:
                    scheduler.remove_job(scheduled_query.job_id)
                except:
                    pass  # Job might not exist
            
            # Delete the scheduled query
            db.delete(scheduled_query)
            db.commit()
            
            request.session["success_message"] = "Scheduled query deleted successfully!"
        
        return RedirectResponse("/db/query_management", status_code=303)
    except Exception as e:
        return RedirectResponse("/db/query_management", status_code=303)
