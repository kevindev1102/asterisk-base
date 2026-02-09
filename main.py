from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from ami import create_extension, delete_extension, list_extensions, get_active_channels, get_sip_peers
from cdr import minutes_by_extension, calls_by_extension, summary_by_date, recent_calls
from config import API_HOST, API_PORT

app = FastAPI(
    title="Asterisk API",
    description="API REST para gestionar Asterisk y consultar CDR",
    version="1.0.0",
)


# --- Modelos ---

class ExtensionRequest(BaseModel):
    ext: str
    password: str


# --- Endpoints de Extensiones (AMI) ---

@app.get("/extensions", tags=["Extensions"])
def get_extensions():
    """Listar extensiones PJSIP."""
    try:
        data = list_extensions()
        return {"extensions": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/extensions", tags=["Extensions"])
def add_extension(req: ExtensionRequest):
    """Crear una extension PJSIP."""
    try:
        create_extension(req.ext, req.password)
        return {"status": "ok", "extension": req.ext}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/extensions/{ext}", tags=["Extensions"])
def remove_extension(ext: str):
    """Eliminar una extension PJSIP."""
    try:
        delete_extension(ext)
        return {"status": "ok", "extension": ext}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Endpoints de Estado (AMI) ---

@app.get("/channels", tags=["Status"])
def channels():
    """Canales activos en Asterisk."""
    try:
        data = get_active_channels()
        return {"channels": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/peers", tags=["Status"])
def peers():
    """Peers PJSIP registrados."""
    try:
        data = get_sip_peers()
        return {"peers": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Endpoints de CDR ---

@app.get("/cdr/minutes", tags=["CDR"])
def get_minutes(start_date: str = Query(..., description="Fecha inicio YYYY-MM-DD")):
    """Minutos por extension desde una fecha."""
    try:
        data = minutes_by_extension(start_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cdr/calls/{extension}", tags=["CDR"])
def get_calls(
    extension: str,
    start_date: str = Query(..., description="Fecha inicio YYYY-MM-DD"),
    end_date: str = Query(..., description="Fecha fin YYYY-MM-DD"),
):
    """Detalle de llamadas de una extension."""
    try:
        data = calls_by_extension(extension, start_date, end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cdr/summary", tags=["CDR"])
def get_summary(
    start_date: str = Query(..., description="Fecha inicio YYYY-MM-DD"),
    end_date: str = Query(..., description="Fecha fin YYYY-MM-DD"),
):
    """Resumen diario de llamadas."""
    try:
        data = summary_by_date(start_date, end_date)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cdr/recent", tags=["CDR"])
def get_recent(limit: int = Query(50, description="Cantidad de registros")):
    """Ultimas llamadas registradas."""
    try:
        data = recent_calls(limit)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Health Check ---

@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=False)
