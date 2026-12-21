
import os
import secrets
import string
import logging
from pathlib import Path
from hmac import compare_digest

import yaml
import snowflake.connector

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("amdor_credential_api")


app = FastAPI(
    title="Amdor Credential API",
    description="Secure backend for the Amdor Snowflake Credential Portal",
    version="1.0.0"
)


# Project paths
PROJECT_DIR = Path(__file__).parent
TEAM_ACCESS_DIR = PROJECT_DIR / "Team_access_automation"

PROFILES_PATH = Path.home() / ".dbt" / "profiles.yml"
PRIVATE_KEY_PATH = TEAM_ACCESS_DIR / "snowflake_private_key.pem"


def connect_to_snowflake():
    """Connect using the existing Snowflake service account."""

    with open(PROFILES_PATH, "r", encoding="utf-8") as file:
        profiles = yaml.safe_load(file)

    profile = profiles["hospital_readmission_pipeline"]
    config = profile["outputs"][profile["target"]]

    return snowflake.connector.connect(
        account=config["account"],
        user="AMDOR_PORTAL_SERVICE",
        private_key_file=str(PRIVATE_KEY_PATH),
        warehouse=config["warehouse"],
        role="AMDOR_PORTAL_ADMIN_ROLE"
    )


def generate_temporary_password():
    """Generate a strong temporary password."""

    characters = (
        string.ascii_uppercase
        + string.ascii_lowercase
        + string.digits
        + "!@#$%*-_"
    )

    password = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%*-_")
    ]

    password += [
        secrets.choice(characters) for _ in range(20)
    ]

    secrets.SystemRandom().shuffle(password)

    return "".join(password)


def verify_api_secret(authorization: str | None):
    """Authenticate requests using the shared API secret."""

    expected_secret = os.getenv("PORTAL_API_SECRET")

    if not expected_secret:
        raise HTTPException(
            status_code=503,
            detail="API authentication is not configured."
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized."
        )

    supplied_secret = authorization.removeprefix("Bearer ").strip()

    if not compare_digest(supplied_secret, expected_secret):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized."
        )


class PasswordResetRequest(BaseModel):
    username: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[A-Z0-9_]+$"
    )


@app.get("/")
def home():
    return {
        "message": "Amdor Credential API is running.",
        "status": "online"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/reset-password")
def reset_password(
    request: PasswordResetRequest,
    authorization: str | None = Header(default=None)
):
    """Reset a verified team member's Snowflake password."""

    verify_api_secret(authorization)

    username = request.username
    temporary_password = generate_temporary_password()

    connection = None
    cursor = None

    try:
        logger.info("Starting password reset for %s", username)

        connection = connect_to_snowflake()
        logger.info("Snowflake connection established.")

        cursor = connection.cursor()

        # The generated password uses a restricted character set.
        # Escape SQL quotes before inserting it into the statement.
        safe_password = temporary_password.replace("'", "''")

        sql = (
            f'ALTER USER "{username}" '
            f"SET PASSWORD = '{safe_password}' "
            "MUST_CHANGE_PASSWORD = TRUE"
        )

        cursor.execute(sql)

        logger.info("Password reset completed for %s", username)

        return {
            "success": True,
            "username": username,
            "temporary_password": temporary_password,
            "message": "Temporary password generated successfully."
        }

    except Exception:
        # Record the full error locally, never expose it to the browser.
        logger.exception("PASSWORD RESET FAILED for %s", username)

        raise HTTPException(
            status_code=500,
            detail="Password reset failed. Contact the project administrator."
        )

    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                logger.exception("Failed to close Snowflake cursor.")

        if connection:
            try:
                connection.close()
            except Exception:
                logger.exception("Failed to close Snowflake connection.")
