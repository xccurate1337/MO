import os
import sqlite3
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from .database.baza_dannyh import sozdat_tablicy_bd
from .api.marshruty_api import marshrutizator

app = FastAPI(
    title="VEYRA Credit Risk Assessment API",
    description="API оценки кредитного риска (CatBoost, Random Forest, Logistic Regression, SHAP, RAG)",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Запуск сервера и проверка базы данных при старте
@app.on_event("startup")
def zapusk_servera():
    print("VEYRA Backend starting up...")
    sozdat_tablicy_bd()
    print("Database verified and ready.")


app.include_router(marshrutizator)


# Обработка ошибок базы данных SQLite
@app.exception_handler(sqlite3.Error)
async def obrabotka_oshibki_bd(request: Request, exc: sqlite3.Error):
    return JSONResponse(
        status_code=503,
        content={
            "detail": f"База данных SQLite недоступна: {str(exc)}",
            "error_code": "DB_UNAVAILABLE"
        }
    )


# Раздача собранного frontend, если он существует
FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def otdat_frontend(full_path: str):
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
else:
    @app.get("/")
    def glavnaya_stranitsa():
        return {
            "message": "VEYRA Credit Risk API is running",
            "docs_url": "/docs",
            "status": "operational"
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
