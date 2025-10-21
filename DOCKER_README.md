# SQL Query Runner - Docker Setup

This application can be easily deployed using Docker and Docker Compose.

## Prerequisites

- Docker
- Docker Compose

## Quick Start

1. **Clone or download the project files**

2. **Update email configuration** (optional):
   Edit the `docker-compose.yml` file and update the email environment variables:
   ```yaml
   environment:
     - MAIL_USERNAME=your_email@gmail.com
     - MAIL_PASSWORD=your_app_password
     - MAIL_FROM=your_email@gmail.com
   ```

3. **Update database credentials** (optional):
   Edit the `docker-compose.yml` file and update the PostgreSQL credentials:
   ```yaml
   postgres:
     environment:
       - POSTGRES_DB=sql_query_runner
       - POSTGRES_USER=postgres
       - POSTGRES_PASSWORD=your_secure_password
   ```

4. **Build and run the application**:
   ```bash
   docker-compose up --build
   ```

5. **Access the application**:
   Open your browser and go to: `http://localhost:8021`

## Docker Commands

### Build and start:
```bash
docker-compose up --build
```

### Start in background:
```bash
docker-compose up -d --build
```

### Stop the application:
```bash
docker-compose down
```

### View logs:
```bash
docker-compose logs -f
```

### Rebuild without cache:
```bash
docker-compose build --no-cache
docker-compose up
```

## Configuration

### Environment Variables

The following environment variables can be configured in `docker-compose.yml`:

- `DATABASE_URL`: PostgreSQL database URL (default: `postgresql+psycopg2://postgres:postgres123@postgres:5432/sql_query_runner`)
- `APP_DB_HOST`: Application database host (default: postgres)
- `APP_DB_PORT`: Application database port (default: 5432)
- `APP_DB_USERNAME`: Application database username (default: postgres)
- `APP_DB_PASSWORD`: Application database password (default: postgres123)
- `APP_DB_NAME`: Application database name (default: sql_query_runner)
- `MAIL_USERNAME`: Email username for notifications
- `MAIL_PASSWORD`: Email password/app password
- `MAIL_FROM`: Sender email address
- `MAIL_PORT`: SMTP port (default: 587)
- `MAIL_SERVER`: SMTP server (default: smtp.gmail.com)
- `MAIL_STARTTLS`: Enable STARTTLS (default: True)
- `MAIL_SSL_TLS`: Enable SSL/TLS (default: False)
- `MAIL_FROM_NAME`: Sender name (default: SQL Query Runner)
- `SECRET_KEY`: Secret key for sessions (change in production!)

### Static Database Credentials

The application now uses static credentials for MySQL and PostgreSQL connections. Update these in `docker-compose.yml`:

#### MySQL Configuration
- `MYSQL_HOST`: MySQL server host (default: localhost)
- `MYSQL_PORT`: MySQL server port (default: 3306)
- `MYSQL_USERNAME`: MySQL username (default: root)
- `MYSQL_PASSWORD`: MySQL password (default: empty)

#### PostgreSQL Configuration
- `POSTGRES_HOST`: PostgreSQL server host (default: localhost)
- `POSTGRES_PORT`: PostgreSQL server port (default: 5432)
- `POSTGRES_USERNAME`: PostgreSQL username (default: postgres)
- `POSTGRES_PASSWORD`: PostgreSQL password (default: empty)

### Volumes

- `postgres_data:/var/lib/postgresql/data`: Persistent storage for PostgreSQL database
- `./static:/app/static`: Static files (for development)
- `./templates:/app/templates`: Template files (for development)

## Production Deployment

For production deployment:

1. **Change the secret key**:
   ```yaml
   environment:
     - SECRET_KEY=your_very_secure_secret_key_here
   ```

2. **Use a reverse proxy** (nginx, traefik, etc.) for SSL termination

3. **Set up proper email credentials** for notifications

4. **Consider using PostgreSQL** instead of SQLite for better performance:
   ```yaml
   environment:
     - DATABASE_URL=postgresql://user:password@postgres:5432/sqlqueryrunner
   ```

## Password Management

The application now uses plain text password storage for easy database management. You can manage passwords directly in the database or using the provided script.

### Using the Password Management Script

```bash
# List all users
python manage_passwords.py list

# Update a user's password
python manage_passwords.py update user@example.com newpassword

# Create a new user
python manage_passwords.py create user@example.com password

# Delete a user
python manage_passwords.py delete user@example.com
```

### Direct Database Management

You can also manage passwords directly in PostgreSQL:

```sql
-- Connect to the database
psql -h localhost -p 5432 -U postgres -d sql_query_runner

-- List all users
SELECT id, email, password, created_at FROM users;

-- Update a user's password
UPDATE users SET password = 'newpassword' WHERE email = 'user@example.com';

-- Create a new user
INSERT INTO users (email, password, created_at) VALUES ('user@example.com', 'password', NOW());
```

## Features

- ✅ **User Authentication**: Sign up and login system
- ✅ **Static Database Connections**: Pre-configured MySQL, PostgreSQL, and SQL Server connections
- ✅ **Database Selection**: Easy dropdown selection of database type and specific database
- ✅ **Query Execution**: Run SQL queries with results display
- ✅ **Query History**: Track all executed queries per user
- ✅ **Saved Queries**: Save and reuse queries
- ✅ **Scheduled Queries**: Schedule queries with email notifications
- ✅ **CSV Export**: Download query results as CSV
- ✅ **Email Notifications**: Get notified when scheduled queries run
- ✅ **Simplified Interface**: No need to enter credentials manually

## Troubleshooting

### Port already in use:
If port 8021 is already in use, change it in `docker-compose.yml`:
```yaml
ports:
  - "8022:8021"  # Use port 8022 instead
```

### Database Connection Issues

If you're getting connection errors like `Unknown MySQL server host '@220@archmssql.archtelecom.net'`, this usually means:

1. **Wrong credentials in docker-compose.yml**: Update the MySQL/PostgreSQL credentials in the `environment` section
2. **Network connectivity**: Ensure the database server is accessible from Docker
3. **Port conflicts**: Make sure the ports aren't already in use

### Test Database Connections

Use the provided test script to verify your database connections:

```bash
# Test connections inside Docker container
docker exec -it sql-query-runner-app python test_connections.py

# Or test locally (set environment variables first)
python test_connections.py
```

### MySQL Connection Issues

- Verify MySQL server is running and accessible
- Check firewall settings
- Ensure MySQL user has proper permissions
- Test connection with: `mysql -h archmssql.archtelecom.net -P 220 -u root -p`

### SQL Server Connection Issues

- Ensure SQL Server is running and accessible
- Check if SQL Server Authentication is enabled (not just Windows Authentication)
- Verify the user has proper permissions
- Test connection with: `sqlcmd -S your_server -U sa -P your_password`
- Make sure ODBC Driver 17 for SQL Server is installed (included in Docker image)

### Database issues:
The PostgreSQL database is stored in the `postgres_data` volume. If you need to reset it:
```bash
docker-compose down
docker volume rm sql-query-runner_postgres_data
docker-compose up --build
```

### Email not working:
Check your email credentials and ensure you're using app passwords for Gmail.

## Support

For issues or questions, check the application logs:
```bash
docker-compose logs -f sql-query-runner
```
