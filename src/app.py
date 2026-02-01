"""AWS Lambda handler for finbot daily digest."""

import logging
import json

from config import Config
from jobs.daily_digest import run_daily_digest

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """Lambda entry point invoked by EventBridge."""
    logger.info("finbot handler invoked. event=%s", json.dumps(event, default=str))

    cfg = Config()
    archive = run_daily_digest(cfg)

    logger.info("finbot handler complete. status=%s", archive.get("status"))
    return {
        "statusCode": 200,
        "body": json.dumps({
            "run_id": archive["run_id"],
            "status": archive["status"],
            "errors_count": len(archive["errors"]),
        }),
    }
