from fastapi import FastAPI
from .config.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(
	title = "MACHINE LEARNING Microservice",
	description = "Service de machine learning et de prediction",
	version = "1.0.0"
)

app.include_router(routes_ml.router, prefix="/ML", tags=["Machine Learning"])
app.inlcude_router(routes_predict.router, prefix="Prediction/", tags=["Prediction"])



@app.get("/")
def home():
    return {"hello heu"}