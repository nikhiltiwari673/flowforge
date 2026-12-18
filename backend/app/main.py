from fastapi import FastAPI
app=FastAPI(
    title="Flowforge API",
    description="All-in-one Automation platform",
    version="0.1.0"
    )
@app.get("/")
async def root():
    return {
        "message": "Welcome to Flowforge API",
        "status": "healthy",
        "application": "Flowforge API"
    }  

@app.get("/api/v1/health")
async def health_check():
    return{
        "status": "healthy",
        "application": "Flowforge API"
    }
