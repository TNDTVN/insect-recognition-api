# src/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.routers import auth, profile, user, detection, species, statistics, history, feedback, models
from .api.routers.admin import users as admin_users, history as admin_history, feedback as admin_feedback
from .core.database import Base, engine
from fastapi.staticfiles import StaticFiles

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount thư mục public để truy cập ảnh
app.mount("/public", StaticFiles(directory="src/public"), name="public")

# Create tables
Base.metadata.create_all(bind=engine)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(user.router, prefix="/user", tags=["user"])
app.include_router(detection.router, prefix="/detection", tags=["detection"])
app.include_router(species.router, prefix="/species", tags=["species"])
app.include_router(statistics.router, prefix="/statistics",
                   tags=["statistics"])
app.include_router(history.router, prefix="/history", tags=["history"])
app.include_router(feedback.router, prefix="/feedback", tags=["feedback"])
app.include_router(profile.router, prefix="/profile", tags=["profile"])
app.include_router(models.router, prefix="/models", tags=["models"])

# Include admin routers
app.include_router(admin_users.router, prefix="/user/admin",
                   tags=["admin-users"])
app.include_router(admin_history.router,
                   prefix="/history/admin", tags=["admin-history"])
app.include_router(admin_feedback.router,
                   prefix="/feedback/admin", tags=["admin-feedback"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
