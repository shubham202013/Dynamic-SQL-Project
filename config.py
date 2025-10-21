import os

SECRET_KEY = os.getenv("SECRET_KEY", "your_secret_key_here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Email Configuration
MAIL_USERNAME = os.getenv("MAIL_USERNAME", "reports-arch@archtelecom.net")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "gtdrlknjfjqhvzsj")
MAIL_FROM = os.getenv("MAIL_FROM", "reports-arch@archtelecom.net")
MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.office365.com")
MAIL_STARTTLS = os.getenv("MAIL_STARTTLS", "True").lower() == "true"
MAIL_SSL_TLS = os.getenv("MAIL_SSL_TLS", "False").lower() == "true"
MAIL_FROM_NAME = os.getenv("MAIL_FROM_NAME", "SQL Query Runner")

# Static Database Credentials
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_USERNAME = os.getenv("MYSQL_USERNAME", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_USERNAME = os.getenv("POSTGRES_USERNAME", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

SQLSERVER_HOST = os.getenv("SQLSERVER_HOST", "localhost")
SQLSERVER_PORT = os.getenv("SQLSERVER_PORT", "1433")
SQLSERVER_USERNAME = os.getenv("SQLSERVER_USERNAME", "sa")
SQLSERVER_PASSWORD = os.getenv("SQLSERVER_PASSWORD", "")
SQLSERVER_DATABASE = os.getenv("SQLSERVER_DATABASE", "master")

# Application Database Configuration (PostgreSQL)
APP_DB_HOST = os.getenv("APP_DB_HOST", "localhost")
APP_DB_PORT = os.getenv("APP_DB_PORT", "5432")
APP_DB_USERNAME = os.getenv("APP_DB_USERNAME", "postgres")
APP_DB_PASSWORD = os.getenv("APP_DB_PASSWORD", "")
APP_DB_NAME = os.getenv("APP_DB_NAME", "sql_query_runner")

# Build PostgreSQL URL for application database
DATABASE_URL = os.getenv("DATABASE_URL", f"postgresql+psycopg2://{APP_DB_USERNAME}:{APP_DB_PASSWORD}@{APP_DB_HOST}:{APP_DB_PORT}/{APP_DB_NAME}")