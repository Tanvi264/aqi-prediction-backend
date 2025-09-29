import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from dotenv import load_dotenv

from app.data_ingestion import retrieve_historical_data, ingest_data_for_city
from app.ml_service import predict_aqi, PredictionInput

# Load all environment variables from the .env file
load_dotenv()

# --- Security and Authentication Setup ---
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- Dummy User Database (for demonstration purposes) ---
# The password for "testpassword" is pre-hashed here.
fake_users_db = {
    "testuser": {
        "username": "testuser",
        "hashed_password": "$2b$12$LZ.6.eWpkHXwM6wlTLG9MeM8BgQ9iBBqcMzc3z4gyYCRu0IiIjnzm",
        "disabled": False,
    }
}

# --- Authentication Utility Functions ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_user(db, username: str):
    return db.get(username)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Dependency to get the current authenticated user from a token
async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None: raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = get_user(fake_users_db, username=username)
    if user is None or user.get("disabled"):
        raise credentials_exception
    return user

# --- FastAPI App Initialization ---
app = FastAPI(
    title="Air Quality Prediction API",
    description="An API to fetch air quality data from government sources, store it, and serve predictions.",
    version="1.2.0"
)

# --- API Endpoints ---
@app.post("/token", tags=["Authentication"], summary="User Login")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(fake_users_db, form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user["username"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/v1/data/{city}", tags=["Data"], summary="Get Historical AQI Data")
async def get_historical_data_endpoint(city: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    data = await retrieve_historical_data(city)
    if isinstance(data, dict) and "error" in data:
        raise HTTPException(status_code=503, detail=data["error"])
    if not data:
        raise HTTPException(status_code=404, detail=f"Data for city '{city}' not found.")
    return {"city": city, "data": data}

@app.post("/api/v1/ingest/{city}", tags=["Data"], summary="Trigger Data Ingestion for a City")
async def trigger_ingestion(city: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    result = await ingest_data_for_city(city)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return {"status": "success", "ingested_data": result}

@app.post("/api/v1/predict", tags=["Machine Learning"], summary="Predict AQI from Sensor Data")
async def predict_air_quality(input_data: PredictionInput, current_user: Dict[str, Any] = Depends(get_current_user)):
    prediction = predict_aqi(input_data)
    if prediction == -1.0:
        raise HTTPException(status_code=503, detail="Model is not available for prediction.")
    return {"predicted_aqi": prediction}

@app.get("/", tags=["General"], summary="Root Endpoint", include_in_schema=False)
def read_root():
    return {"message": "Welcome to the AQI Prediction API. Visit /docs for interactive documentation."}