import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import catboost
# get absolute path
DIRPATH = os.path.dirname(os.path.realpath(__file__))

model_path = os.path.join(DIRPATH, 'model.json')
model = catboost.CatBoostRegressor()
model = model.load_model(model_path, format='json')

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.post("/predict")
async def predict(car: Request):
    data = await car.json()
    print(data)
    if isinstance(data, list):
        try:
            data = pd.DataFrame({
                'engine': [data[0]],
                'fwd_4wd': [data[1]],
                'speed_box': [data[2]],
                'hurd': [data[3]],
                'car': [data[4]],
                'motor': [data[5]],
                'color': [data[6]],
                'manufactured_year': [data[7]],
                'imported_year': [data[8]],
                'mileage': [data[9]]
                })
        except:
            return {'status': 400, 'error':'Data must have correct keys or must be a list of 6 elements'}
    elif isinstance(data, dict):
        if all([ True if x in ['car', 'motor', 'color', 'manufactured_year', 'imported_year', 'mileage', 'speed_box', 'fwd_4wd', 'engine', 'hurd'] else False for x in data.keys()]):
            data = pd.DataFrame(data)
        else:
            return {'status': 400, 'error':'Data must have correct keys or must be a list of 6 elements'}
    response = model.predict(data)
    return {'result': list(response)}