import uvicorn

from app.api import create_app

if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=8000, proxy_headers=False, server_header=False)
