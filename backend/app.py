"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import campaigns, generation, health

app = FastAPI(
    title="Meta PCA Draft Generator API",
    description="Backend API for automated Post-Campaign Analysis draft generation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(campaigns.router)
app.include_router(generation.router)


if __name__ == "__main__":
    import uvicorn
    from backend import config

    uvicorn.run("backend.app:app", host=config.API_HOST, port=config.API_PORT, reload=True)
