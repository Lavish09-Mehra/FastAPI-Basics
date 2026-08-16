from fastapi import FastAPI, Path, HTTPException, Query, Request

from fastapi.responses import HTMLResponse # -- This Helps to send HTMl Code on browser
from fastapi.templating import Jinja2Templates # -- Use to render HTML pages via Request from fastapi

app = FastAPI()
import json

#This is main line that tells our FastAPI to Render the HTML page from templates folder
templates = Jinja2Templates(directory="templates")

#This function help us to fetch data from users.json
def users():
    with open('users.json', 'r') as fs:
        data = json.load(fs)

        return data
    
@app.get('/', response_class = HTMLResponse )
def hello():
    return """
    <html>
        <body>
            <h1>Thanks to visit the FastAPI based project.. </h1>
            <p>This project is made via python from it's server side lib. FastAPI like express but for JavaScript </p>
        </body>
    </html>
    """

@app.get("/about")
def about(req: Request):
    return templates.TemplateResponse(
        request=req,
        name="index.html"
    )

@app.get('/users')
def views():
    data = users()

    return data

@app.get('/users/{user_id}')
def userbyid(user_id: str = Path(..., description = 'ID of users in integer...', example='1')):
    data = users()

    for user in data:
        if user["id"] == int(user_id):
            return user

    raise HTTPException(status_code=404, detail='user not found')

@app.get('/sort-users')
def sort_users(sort_by: str = Query(..., description='You can sort on the basis of gender and car'), order: str= Query('asc', description='either ascending or descending')):
    valid_query = ['gender', 'car']
    order_feild = ['asc', 'desc']

    if sort_by not in valid_query:
        raise HTTPException(status_code=400, detail=f'Invalid field please select from {valid_query}')
    if order not in order_feild:
        raise HTTPException(status_code=400, detail=f'Invalid field please select from {order_feild}')

    data = users()

    sort_order = True if order=='desc' else False
    sorted_data = sorted(data, key=lambda x: x.get(sort_by, 0), reverse = sort_order)
    return sorted_data