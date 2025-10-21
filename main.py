from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from auth.routes import router as auth_router
from db.connection import router as db_router, Base, engine
from auth.models import User, SavedQuery, DatabaseCredential, ScheduledQuery, QueryHistory  # Import models to register them with Base
from config import SECRET_KEY
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
import json
import atexit

app = FastAPI(title="SQL Query Runner App")

# Add session middleware
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

# Create all database tables
Base.metadata.create_all(bind=engine)

# Initialize scheduler
scheduler = BackgroundScheduler()
scheduler.start()

# Store scheduler globally for access from routes
app.state.scheduler = scheduler

# Cleanup scheduler on shutdown
atexit.register(lambda: scheduler.shutdown())

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(auth_router, prefix="/auth")
app.include_router(db_router, prefix="/db")

@app.get("/")
def home(request: Request):
    # Check if user is logged in
    if "user_email" in request.session and "user_id" in request.session:
        return RedirectResponse("/db/dashboard", status_code=303)
    return templates.TemplateResponse("index.html", {"request": request})
