import logging

import requests

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder

from app.workflow import run_workflow

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Trace Collector",
    description=(
        "On-demand collection and processing of CAN and power measurements"
    ),
    version="0.1.0"
)

def handle_upstream_error(
    error: requests.RequestException
):

    logger.error(
        "Measurement API request failed: %s",
        error
    )

    if isinstance(error, requests.Timeout):

        raise HTTPException(
            status_code=504,
            detail="Measurement API request timed out"
        ) from error

    if isinstance(error, requests.HTTPError):

        if error.response is not None:

            if error.response.status_code == 404:

                raise HTTPException(
                    status_code=404,
                    detail="Measurement not found"
                ) from error

            if error.response.status_code == 400:

                raise HTTPException(
                    status_code=400,
                    detail="Invalid measurement request"
                ) from error

    raise HTTPException(
        status_code=502,
        detail="Measurement API request failed"
    ) from error

def execute_workflow(
    measurement_id: str | None = None
):

    try:

        result = run_workflow(
            measurement_id=measurement_id
        )

        return jsonable_encoder({
            "status": "completed",
            **result
        })

    except requests.RequestException as error:

        handle_upstream_error(error)

    except ValueError as error:

        logger.warning(
            "Workflow validation failed: %s",
            error
        )

        raise HTTPException(
            status_code=422,
            detail="Measurement processing validation failed"
        ) from error

    except Exception as error:

        logger.exception("Workflow execution failed")

        raise HTTPException(
            status_code=500,
            detail="Internal workflow execution error"
        ) from error

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "trace-collector"
    }

@app.post("/process/latest")
def process_latest():
    return execute_workflow()

@app.post("/process/{measurement_id}")
def process_by_id(measurement_id: str):
    return execute_workflow(
        measurement_id=measurement_id
    )