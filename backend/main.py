from fastapi import FastAPI

app = FastAPI(title="Baby Activity Tracker API")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Baby Activity Tracker API"}
