from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json
import logging
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def execute_scheduled_query(scheduled_query_id: int):
    """Execute a scheduled query"""
    try:
        # Create database session
        from db.connection import SessionLocal
        db = SessionLocal()
        
        try:
            from auth.models import ScheduledQuery
            from email_service import send_query_result_email_sync
            
            # Get the scheduled query
            scheduled_query = db.query(ScheduledQuery).filter(
                ScheduledQuery.id == scheduled_query_id
            ).first()
            
            if not scheduled_query or not scheduled_query.is_active:
                logger.info(f"Scheduled query {scheduled_query_id} not found or inactive")
                return
            
            # Build connection URL
            if scheduled_query.db_password:
                if scheduled_query.db_type == "mysql":
                    url = f"mysql+mysqlconnector://{scheduled_query.db_username}:{scheduled_query.db_password}@{scheduled_query.db_host}/{scheduled_query.database_name}"
                else:
                    url = f"postgresql+psycopg2://{scheduled_query.db_username}:{scheduled_query.db_password}@{scheduled_query.db_host}/{scheduled_query.database_name}"
            else:
                if scheduled_query.db_type == "mysql":
                    url = f"mysql+mysqlconnector://{scheduled_query.db_username}@{scheduled_query.db_host}/{scheduled_query.database_name}"
                else:
                    url = f"postgresql+psycopg2://{scheduled_query.db_username}@{scheduled_query.db_host}/{scheduled_query.database_name}"
            
            # Execute the query
            db_engine = create_engine(url)
            query_result = None
            
            try:
                with db_engine.connect() as connection:
                    result = connection.execute(text(scheduled_query.query_text))
                    
                    if result.returns_rows:
                        rows = result.fetchall()
                        columns = list(result.keys())
                        data = [list(row) for row in rows]
                        row_count = len(rows)
                        
                        query_result = {
                            "success": True,
                            "data": data,
                            "columns": columns,
                            "row_count": row_count,
                            "execution_time": datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
                        }
                        
                        logger.info(f"Scheduled query '{scheduled_query.query_name}' executed successfully. Rows returned: {row_count}")
                    else:
                        connection.commit()
                        row_count = result.rowcount
                        
                        query_result = {
                            "success": True,
                            "data": None,
                            "columns": [],
                            "row_count": row_count,
                            "execution_time": datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
                        }
                        
                        logger.info(f"Scheduled query '{scheduled_query.query_name}' executed successfully. Rows affected: {row_count}")
                        
            except Exception as query_error:
                query_result = {
                    "success": False,
                    "error": str(query_error),
                    "execution_time": datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
                }
                logger.error(f"Scheduled query '{scheduled_query.query_name}' failed: {str(query_error)}")
            
            db_engine.dispose()
            
            # Send email notification if enabled
            if scheduled_query.send_email and scheduled_query.email_to:
                try:
                    email_sent = send_query_result_email_sync(
                        to_email=scheduled_query.email_to,
                        subject=scheduled_query.email_subject or f"Query Results: {scheduled_query.query_name}",
                        body=scheduled_query.email_body or f"Here are the results from your scheduled query '{scheduled_query.query_name}'.",
                        query_name=scheduled_query.query_name,
                        query_result=query_result,
                        attach_csv=scheduled_query.attach_csv
                    )
                    
                    if email_sent:
                        logger.info(f"Email notification sent for scheduled query '{scheduled_query.query_name}'")
                    else:
                        logger.error(f"Failed to send email notification for scheduled query '{scheduled_query.query_name}'")
                        
                except Exception as email_error:
                    logger.error(f"Email notification failed for scheduled query '{scheduled_query.query_name}': {str(email_error)}")
            
            # Update scheduled query stats
            scheduled_query.last_run = datetime.utcnow()
            scheduled_query.run_count += 1
            
            # If it's a one-time query, deactivate it
            if scheduled_query.schedule_type == "once":
                scheduled_query.is_active = False
                logger.info(f"One-time scheduled query '{scheduled_query.query_name}' completed and deactivated")
            
            db.commit()
            
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Error executing scheduled query {scheduled_query_id}: {str(e)}")

def create_scheduler_trigger(schedule_type: str, schedule_value: str):
    """Create appropriate APScheduler trigger based on schedule type and value"""
    schedule_data = json.loads(schedule_value)
    
    if schedule_type == "once":
        # Schedule for specific date/time
        run_date = datetime.fromisoformat(schedule_data["run_date"])
        return DateTrigger(run_date=run_date)
    
    elif schedule_type == "interval":
        # Schedule with interval
        if "minutes" in schedule_data:
            return IntervalTrigger(minutes=schedule_data["minutes"])
        elif "hours" in schedule_data:
            return IntervalTrigger(hours=schedule_data["hours"])
        elif "days" in schedule_data:
            return IntervalTrigger(days=schedule_data["days"])
        elif "weeks" in schedule_data:
            return IntervalTrigger(weeks=schedule_data["weeks"])
    
    elif schedule_type == "cron":
        # Cron-style scheduling
        return CronTrigger(
            year=schedule_data.get("year"),
            month=schedule_data.get("month"),
            day=schedule_data.get("day"),
            week=schedule_data.get("week"),
            day_of_week=schedule_data.get("day_of_week"),
            hour=schedule_data.get("hour"),
            minute=schedule_data.get("minute"),
            second=schedule_data.get("second")
        )
    
    else:
        raise ValueError(f"Unknown schedule type: {schedule_type}")

