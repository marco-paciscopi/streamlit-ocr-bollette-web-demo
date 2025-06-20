import copy
import hashlib
import logging
import uuid
from typing import Annotated, Any, Callable

import google.cloud.logging
import secure
from fastapi import (
    FastAPI,
    Header,
    Request,
    Response,
    responses,
    status,
)
from fastapi.exceptions import HTTPException

from src.utils.sanitize import sanitize_dict
from src.conf import BASE_ROUTE, LOGGING_LEVEL, Bill


def hash_case_insensitive(value: str) -> str:
    """
    Returns a SHA-256 hash of the input string, case-insensitive.
    """
    if not isinstance(value, str):
        return value
    return hashlib.sha256(value.lower().encode("utf-8")).hexdigest()


def mask_sensitive_fields(results: dict) -> dict:
    """
    Returns a copy of results with sensitive fields hashed (case-insensitive).
    """
    masked = copy.deepcopy(results)
    extracted = masked.get("extracted_fields", {})
    for key in ("name", "surname", "fiscal_code"):
        if key in extracted and extracted[key]:
            extracted[key] = hash_case_insensitive(extracted[key])
    return masked


# Setup logging
client = google.cloud.logging.Client()
client.setup_logging()
logging.getLogger().setLevel(LOGGING_LEVEL)

app = FastAPI(
    title="DataLens Bollette Evaluation Web",
    summary="DataLens Bollette evaluation web receives via HTTP request the groundtruth related to a predicted bill.",
    openapi_url=f"{BASE_ROUTE}/openapi.json",
    docs_url=f"{BASE_ROUTE}/docs",
)

# Set security headers in responses
secure_headers = secure.Secure(
    csp=secure.ContentSecurityPolicy(),
    permissions=secure.PermissionsPolicy(),
    xxp=secure.XXSSProtection().set("1; mode=block"),
)


@app.middleware("http")
async def set_secure_headers(request: Request, call_next: Callable) -> Response:
    response = await call_next(request)
    secure_headers.framework.fastapi(response)
    response.headers["Feature-Policy"] = (
        "accelerometer=(),autoplay=(),camera=(),"
        "display-capture=(),document-domain=(),encrypted-media=(),"
        "fullscreen=(),geolocation=(),gyroscope=(),magnetometer=(),"
        "microphone=(),midi=(),payment=(),picture-in-picture=(),"
        "publickey-credentials-get=(),screen-wake-lock=(),sync-xhr=(),"
        "usb=(),web-share=(),xr-spatial-tracking=()"
    )
    return response


@app.post(BASE_ROUTE, status_code=status.HTTP_200_OK)
async def main(
    bill: Bill,
    host: Annotated[
        str,
        Header(
            description="The host of the request.",
            # equal to the host of the server ilb-nonprod\.internal\.gcp" where nonprod can either be nonprod or prod
            regex=r"^ilb-(non|pre)?prod\.internal\.gcp$",
        ),
    ],  # prevent SSRF
    x_forwarded_for: Annotated[
        str,
        Header(description="The forward of the request. Must not be set."),
    ],  # prevent SSRF
    x_api_key: Annotated[
        str, Header(description="The API key, can be set empty.")
    ] = "",
) -> Any:  # noqa: ANN401
    """Main function to process the request

    Args:
        x_api_key (Annotated[str, Header()]): The API key
        content_type (Annotated[str, Header()]): The content type of the request
        content_length (Annotated[int, Header()]): The content length of the request
        request (Request): The request object

    Raises:
        HTTPException: If the request is not valid

    Returns:
        dict: The response
    """
    # DEFINE VARS
    request_uuid = str(uuid.uuid4())
    logging.info(
        "START - processing request with UUID: %s",
        request_uuid,
        extra={"request_uuid": request_uuid},
    )

    # REQUEST VALIDATION
    # Drop requests with x_forwarded_for header containing "qualysperiscope.com"
    if "qualysperiscope.com" in x_forwarded_for:
        error_message = "The header x_forwarded_for not valid"
        logging.exception(error_message, extra={"request_uuid": request_uuid})
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message,
        )

    bill_sanitized = sanitize_dict(bill.model_dump())
    bill_masked = mask_sensitive_fields(bill_sanitized)

    logging.info(
        bill_masked,
        extra={
            "labels": {
                "x_api_key": x_api_key,
                "request_uuid": request_uuid,
                "sink": True,
            }
        },
    )

    logging.info(
        "END - processing request with UUID: %s",
        request_uuid,
        extra={"request_uuid": request_uuid},
    )

    return responses.JSONResponse(
        content=bill_sanitized, status_code=status.HTTP_200_OK
    )
