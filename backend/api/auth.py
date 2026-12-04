from secrets import compare_digest
from fastapi import Header, HTTPException
from .. import config

def authorized(x_demo_key: str = Header(default="")):
    if config.WORKSPACE_ACCESS == "shared-demo":
        return
    if config.WORKSPACE_ACCESS == "unconfigured":
        raise HTTPException(503, "Configure a workspace key or explicitly enable the shared text demo.")
    if not compare_digest(x_demo_key.encode(), config.ACCESS_KEY.encode()):
        raise HTTPException(401, "A valid workspace key is required.")
