#!/usr/bin/env python3
"""
Скрипт для запуска FastAPI приложения
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8080,
        reload=True
    )
