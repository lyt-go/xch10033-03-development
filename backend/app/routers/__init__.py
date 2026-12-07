"""业务路由汇总：办理板等专用路由须先于通配资源路由注册。"""
from __future__ import annotations

from app.routers import feedback_board, resource

ROUTERS = [feedback_board, resource]
