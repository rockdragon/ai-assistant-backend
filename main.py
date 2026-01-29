from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config.config import Config
from src.database import db
from src.app.logger import logger
from src.app.constants import Constants
from src.app.exception_handler import global_exception_handler
from src.services.openai_service import init_openai
from src.services.langgraph.conversation_service import conversatino_agent_life_span
from src.routers import api_routers, manage_api_routers, langgraph_api_routers

logger.info('load Config...')
Config.load_config()

logger.info('init OpenAI Client...')
init_openai()

logger.info('init DB...')
db.init_db()

logger.info('load web app...')
app = FastAPI(lifespan=conversatino_agent_life_span)
# app = FastAPI()

# register GLOBAL exception handler
app.add_exception_handler(Exception, global_exception_handler)

app.include_router(api_routers.api_router)
app.include_router(manage_api_routers.manage_api_router)
app.include_router(langgraph_api_routers.conversation_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=Constants.origins,
    allow_credentials=True,  # when if needed to use cookie or Authorization header
    allow_methods=["*"],  # allow all GET/POST requests
    allow_headers=["*"],  # allow all request headers
)
