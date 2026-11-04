from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session


def open_session(request: Request) -> Iterator[Session]:
    sessions = request.app.state.sessions
    if sessions is None:
        raise HTTPException(503, "Database is unavailable.")
    with sessions() as session:
        yield session


Database = Annotated[Session, Depends(open_session)]
