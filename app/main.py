from fastapi import FastAPI
import psutil
import docker
import os
from dask.distributed import Client

DASK_SCHEDULER = os.getenv("DASK_SCHEDULER_ADDRESS")
client = Client(DASK_SCHEDULER)

app = FastAPI()
docker_client = docker.from_env()

MAX_WORKERS = 12
MIN_WORKERS = 2
CPU_UP = 70
CPU_DOWN = 30

@app.get("/")
def root():
    return {"msg": "CPU Parallel Runner Active"}

@app.post("/run")
def run_task():
    import dask.array as da
    arr = da.random.random((20000, 20000), chunks=(2000, 2000))
    result = arr.mean().compute()
    return {"result": float(result)}

@app.post("/autoscale")
def autoscale():
    cpu_load = psutil.cpu_percent(interval=1)
    service = docker_client.services.get("python-autoscaler_worker")
    replicas = service.attrs['Spec']['Mode']['Replicated']['Replicas']

    if cpu_load > CPU_UP and replicas < MAX_WORKERS:
        service.scale(replicas + 1)
        return {"scaled": "up", "workers": replicas + 1}

    if cpu_load < CPU_DOWN and replicas > MIN_WORKERS:
        service.scale(replicas - 1)
        return {"scaled": "down", "workers": replicas - 1}

    return {"scaled": "none", "workers": replicas}
