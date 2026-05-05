"""
Entry point. Run with:

    python run.py
    # or directly:
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
"""

import uvicorn
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
    )
