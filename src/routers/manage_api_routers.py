from fastapi import APIRouter, Request, Depends, HTTPException
from src.config.config import Config
from src.app.constants import Constants
from src.database.user import UserDal
from src.app.responses import Responses
from src.app.utils import Utils

manage_api_router = APIRouter(
    prefix="/api/manage",        # 路由前缀
    tags=["api/manage"],         # Swagger UI 上显示的标签
)


# middleware for check api invoking permission
async def check_api_invoke_permission(request: Request):
    # extract the token from headers
    api_invoke_token = request.headers.get(Constants.API_INVOKE_TOKEN) or ''

    # and check it
    if api_invoke_token != Config.get(Constants.API_INVOKE_TOKEN):
        raise HTTPException(status_code=403, detail="Forbidden")


# authorize a user to call the api
@manage_api_router.post("/authorize", dependencies=[Depends(check_api_invoke_permission)])
async def manage_authorize(user_id: str, platform: str):
    UserDal.authorize(user_id, platform)
    return Responses.ok_response()


# revoke the api calling permission from a user
@manage_api_router.post("/revoke", dependencies=[Depends(check_api_invoke_permission)])
async def manage_authorize(user_id: str, platform: str):
    UserDal.revoke(user_id, platform)
    return Responses.ok_response()

@manage_api_router.post("/list_users", dependencies=[Depends(check_api_invoke_permission)])
async def list_users():
    all_users = UserDal.get_all_users()
    return all_users


@manage_api_router.get("/version")
def manage_version():
    version = Utils.get_app_version()
    return Responses.field_and_value_response("version", version)

