## customized exception handler

from fastapi import Request
from fastapi.responses import JSONResponse
from src.app.logger import logger

async def global_exception_handler(request: Request, ex: Exception):
    logger.exception(ex)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Error!!! please contact the ADMIN and try it again later."}
    )