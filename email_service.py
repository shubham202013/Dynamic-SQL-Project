import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from config import (
    MAIL_USERNAME, MAIL_PASSWORD, MAIL_FROM, MAIL_PORT, 
    MAIL_SERVER, MAIL_STARTTLS, MAIL_SSL_TLS, MAIL_FROM_NAME
)
import pandas as pd
import io
import logging

logger = logging.getLogger(__name__)

def send_query_result_email_sync(
    to_email: str,
    subject: str,
    body: str,
    query_name: str,
    query_result: dict = None,
    attach_csv: bool = False
):
    """Send email with query results using standard Python email library"""
    try:
        # Prepare email content
        email_body = f"""
{body}

Query Details:
- Query Name: {query_name}
- Execution Time: {query_result.get('execution_time', 'N/A') if query_result else 'N/A'}
- Status: {'Success' if query_result and query_result.get('success') else 'Failed'}

"""
        
        if query_result and query_result.get('success'):
            if query_result.get('data'):
                email_body += f"Query Results:\n"
                email_body += f"- Rows returned: {query_result.get('row_count', 0)}\n"
                email_body += f"- Columns: {', '.join(query_result.get('columns', []))}\n\n"
                
                # Add sample data to email body
                if query_result.get('data') and len(query_result['data']) > 0:
                    email_body += "Sample Data (first 5 rows):\n"
                    sample_data = query_result['data'][:5]
                    for i, row in enumerate(sample_data, 1):
                        email_body += f"Row {i}: {', '.join(str(val) if val is not None else 'NULL' for val in row)}\n"
            else:
                email_body += f"Query executed successfully. Rows affected: {query_result.get('row_count', 0)}\n"
        else:
            email_body += f"Query failed with error: {query_result.get('error', 'Unknown error') if query_result else 'Unknown error'}\n"
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Add body to email
        msg.attach(MIMEText(email_body, 'plain'))
        
        # Add CSV attachment if requested and data is available
        if attach_csv and query_result and query_result.get('success') and query_result.get('data'):
            try:
                # Convert query result to DataFrame
                df = pd.DataFrame(query_result['data'], columns=query_result['columns'])
                
                # Create CSV in memory
                csv_buffer = io.StringIO()
                df.to_csv(csv_buffer, index=False)
                csv_content = csv_buffer.getvalue()
                csv_buffer.close()
                
                # Create attachment
                attachment = MIMEBase('application', 'octet-stream')
                attachment.set_payload(csv_content.encode('utf-8'))
                encoders.encode_base64(attachment)
                attachment.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {query_name.replace(" ", "_")}_results.csv'
                )
                msg.attach(attachment)
                
                email_body += f"\nCSV attachment included: {query_name.replace(' ', '_')}_results.csv"
                
            except Exception as e:
                logger.error(f"Failed to create CSV attachment: {str(e)}")
                email_body += f"\nNote: CSV attachment failed to generate: {str(e)}"
        
        # Send email
        server = smtplib.SMTP(MAIL_SERVER, MAIL_PORT)
        if MAIL_STARTTLS:
            server.starttls()
        server.login(MAIL_USERNAME, MAIL_PASSWORD)
        
        text = msg.as_string()
        server.sendmail(MAIL_FROM, to_email, text)
        server.quit()
        
        logger.info(f"Email sent successfully to {to_email} for query '{query_name}'")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return False
