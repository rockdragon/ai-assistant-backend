# AGENTS.md - Guidelines for Agentic Coding Assistants

## Development Commands

```bash
# Install dependencies
uv sync

# Run app (dev with hot reload)
./run.sh  # FASTAPI_ENV=development uv run uvicorn main:app --reload

# Run app (production)
FASTAPI_ENV=production uv run uvicorn main:app --host 0.0.0.0 --port 8000

# Run all tests
uv run pytest

# Run single test file
uv run pytest tests/database/test_user.py -v

# Run specific test function
uv run pytest tests/database/test_user.py::test_add_admin -v

# Lint and format
uv run ruff check src/ tests/
uv run ruff check --fix src/ tests/
uv run ruff format src/ tests/
```

---

## Code Style Guidelines

### Python Version & Tools
- Python 3.11+, `uv` package manager, FastAPI, pytest-asyncio, Ruff (lint/format), Loguru (logging)

### Import Organization
1. Standard library imports
2. Third-party imports
3. Local imports (always use `src.` prefix)

```python
import os
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel
from src.app.logger import logger
from src.config.config import Config
from src.database.user import UserDal
```

### Naming Conventions
- Classes: PascalCase → `UserDal`, `Config`, `ConversationAgent`
- Functions/Variables: snake_case → `create_user()`, `user_id`
- Constants: UPPER_SNAKE_CASE → `API_INVOKE_TOKEN`, `FIXED_SALT`
- Private methods: single underscore → `_build_graph()`
- Database models: PascalCase → `User`, `Base`

### Type Hints
Required for all function signatures and class attributes.

```python
from typing import Optional, Literal

def create_user(platform: str, user_id: str, email: str, name: str):
    ...

def get_user(user_id: str, platform: str) -> Optional[User]:
    ...

def some_function(value: Optional[str] = None, mode: Literal["a", "b", "c"] = "a"):
    ...
```

### Error Handling
```python
try:
    # Some operation
    ...
except Exception as e:
    logger.exception(e)  # Always log with full traceback
    return Responses.error_response("Error message")
```

Global exception handler: `src/app/exception_handler.py`

### Configuration Management
```python
from src.config.config import Config

api_key = Config.get("OPENAI_API_KEY")
Config.set("DEBUG_MODE", True)  # Rare, only for dynamic updates
```

Environment files: `.env.development`, `.env.production` (loaded based on `FASTAPI_ENV`)

### Logging
```python
from src.app.logger import logger

logger.info("Info message")
logger.exception(ex)  # Logs with full traceback
```

Logs rotate at 1MB or daily (12:00 JST), retained 7 days in `logs/app.log`

### Database Pattern (SQLAlchemy 2.0)
Always use context manager for database operations.

```python
class UserDal:
    @staticmethod
    def create_user(platform: str, user_id: str, email: str, name: str):
        user = User(platform=platform, user_id=user_id, email=email, name=name)
        with SessionLocal() as session:
            session.add(user)
            session.commit()
            session.refresh(user)
            return user
```

### API Endpoints
```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from src.app.responses import Responses, ResponseType

api_router = APIRouter(prefix="/api", tags=["api"])

@api_router.websocket("/web/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            data = await ws.receive_json()
            ...
            await ws.send_json(Responses.chat_response(...))
    except WebSocketDisconnect:
        logger.warning("⚠️ WebSocket disconnected")
    except Exception as e:
        logger.exception("❌ WebSocket error")
    finally:
        try:
            await ws.close(code=1000)
        except Exception:
            pass

# Responses
return Responses.ok_response()
return Responses.error_response("User not found")
return Responses.chat_response(ResponseType.ResponseTypeAIWords, ...)
```

### Testing
Mirror source structure in tests directory. Use pytest fixtures for setup.

```python
import pytest

@pytest.fixture
def in_memory_db():
    engine = create_engine("sqlite:///:memory:", ...)
    Base.metadata.create_all(engine)
    yield engine

def test_something(in_memory_db):
    # Test logic
    assert True
```

### Files Never to Commit
- `.env.development`, `.env.production`
- `DB/`, `logs/`, `.ruff_cache/`, `.pytest_cache/`, `__pycache__/`
- `.venv/`

### Project Structure
```
src/
├── app/           # logger.py, constants.py, VOs.py, responses.py, utils.py, exception_handler.py
├── config/        # config.py, development.yaml, production.yaml
├── database/      # db.py, user.py
├── routers/      # api_routers.py, manage_api_routers.py, langgraph_api_routers.py
├── services/      # openai_service.py, langgraph/conversation_service.py
└── agents/        # langgraph/conversation_agent.py, nodes/, session_manager.py, mcp_client.py

tests/             # Mirror src/ structure
```

### Key Environment Variables
- `_JP_SPEAKING_APP_OPENAI_API_KEY` - OpenAI API
- `_JP_SPEAKING_APP_API_INVOKE_TOKEN` - Admin API token
- `_JP_SPEAKING_APP_MCP_SERVER_URL` - MCP server endpoint
- `_JP_SPEAKING_APP_NOTION_API_TOKEN` - Notion integration
- `_JP_SPEAKING_APP_GOOGLE_MAP_API_KEY` - Google Places API
