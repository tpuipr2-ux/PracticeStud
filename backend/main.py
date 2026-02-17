from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv
import logging
from datetime import datetime, timedelta
import asyncio
import asyncpg

# Load environment variables
load_dotenv()

app = FastAPI(title="Smart Practice Backend API")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection pool
DATABASE_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@postgres:5432/{os.getenv('POSTGRES_DB')}"
pool = None

async def init_db_pool():
    global pool
    try:
        pool = await asyncpg.create_pool(DATABASE_URL)
        logger.info("Database connection pool created successfully")
    except Exception as e:
        logger.error(f"Failed to create database connection pool: {e}")

async def cleanup_expired_vacancies():
    """Background task to clean up expired vacancies"""
    while True:
        try:
            if pool:
                async with pool.acquire() as conn:
                    # Update status of expired vacancies to 'expired'
                    await conn.execute("""
                        UPDATE vacancies 
                        SET status = 'expired' 
                        WHERE expires_at IS NOT NULL 
                        AND expires_at < NOW() 
                        AND status = 'published'
                    """)
                    
                    # Optionally delete expired vacancies after some time
                    await conn.execute("""
                        DELETE FROM vacancies 
                        WHERE expires_at IS NOT NULL 
                        AND expires_at < NOW() - INTERVAL '30 days'
                    """)
                    
                    logger.info("Expired vacancies cleaned up")
            
            # Wait for 1 hour before next cleanup
            await asyncio.sleep(3600)
        except Exception as e:
            logger.error(f"Error during cleanup of expired vacancies: {e}")
            # Wait for 1 hour before retrying
            await asyncio.sleep(3600)

@app.on_event("startup")
async def startup_event():
    await init_db_pool()
    
    # Start the background task for cleaning up expired vacancies
    asyncio.create_task(cleanup_expired_vacancies())

@app.get("/")
def read_root():
    return {"message": "Smart Practice Backend API", "status": "running"}

@app.post("/bot/{token}")
async def handle_bot_webhook(request: Request, token: str):
    """Handle incoming bot webhook requests"""
    # Verify token matches our BOT_TOKEN
    expected_token = os.getenv("BOT_TOKEN")
    if token != expected_token:
        raise HTTPException(status_code=403, detail="Invalid token")
    
    # Get JSON payload from Telegram
    payload = await request.json()
    logger.info(f"Received webhook payload: {payload}")
    
    # Process the payload here
    # For now, just return success
    return {"status": "ok"}

@app.get("/api/status")
def get_api_status():
    return {"status": "healthy", "service": "backend"}

@app.get("/api/config")
def get_client_config():
    """Get client-side configuration"""
    return {
        "webAppUrl": os.getenv("WEB_APP_URL"),
        "botUsername": os.getenv("BOT_USERNAME"),
        "apiUrl": os.getenv("REACT_APP_API_URL")
    }

@app.get("/api/vacancies")
async def get_vacancies():
    """Get all published vacancies that haven't expired"""
    if not pool:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT v.*, c.name as company_name 
            FROM vacancies v
            JOIN companies c ON v.company_id = c.id
            WHERE v.status = 'published' 
            AND (v.expires_at IS NULL OR v.expires_at > NOW())
            ORDER BY v.created_at DESC
        """)
        
        vacancies = []
        for row in rows:
            vacancy = dict(row)
            # Convert datetime objects to ISO format strings
            if vacancy['created_at']:
                vacancy['created_at'] = vacancy['created_at'].isoformat()
            if vacancy['updated_at']:
                vacancy['updated_at'] = vacancy['updated_at'].isoformat()
            if vacancy['expires_at']:
                vacancy['expires_at'] = vacancy['expires_at'].isoformat() if vacancy['expires_at'] else None
            vacancies.append(vacancy)
        
        return vacancies

@app.post("/api/vacancies")
async def create_vacancy(
    title: str,
    description: str,
    requirements: str,
    compensation: float = None,
    company_id: int = None,
    major_id: int = None,
    expires_at: str = None  # ISO format date string
):
    """Create a new vacancy with optional expiration date"""
    if not pool:
        raise HTTPException(status_code=500, detail="Database connection not available")
    
    # Validate expires_at if provided
    expires_at_dt = None
    if expires_at:
        try:
            expires_at_dt = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid expires_at format")
    
    async with pool.acquire() as conn:
        # Insert the new vacancy
        row = await conn.fetchrow("""
            INSERT INTO vacancies (
                title, description, requirements, 
                compensation, company_id, major_id, 
                expires_at, status
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'published')
            RETURNING *
        """, title, description, requirements, compensation, company_id, major_id, expires_at_dt)
        
        vacancy = dict(row)
        # Convert datetime objects to ISO format strings
        if vacancy['created_at']:
            vacancy['created_at'] = vacancy['created_at'].isoformat()
        if vacancy['updated_at']:
            vacancy['updated_at'] = vacancy['updated_at'].isoformat()
        if vacancy['expires_at']:
            vacancy['expires_at'] = vacancy['expires_at'].isoformat() if vacancy['expires_at'] else None
        
        return vacancy

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)