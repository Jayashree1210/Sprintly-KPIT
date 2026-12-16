"""Asynchronous polling loop for persistent background jobs."""

import asyncio
import logging

from app.services.jobs import claim_next_job, process_claimed_job

logger = logging.getLogger(__name__)


async def run_worker(
    stop_event: asyncio.Event,
    poll_interval: float = 2.0,
) -> None:
    """Poll for work without blocking the API event loop."""
    logger.info("Background job polling started")
    while not stop_event.is_set():
        try:
            job_id = await asyncio.to_thread(claim_next_job)
            if job_id is not None:
                await asyncio.to_thread(process_claimed_job, job_id)
                continue
        except Exception:
            logger.exception("Background job polling failed")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=poll_interval)
        except TimeoutError:
            pass
    logger.info("Background job polling stopped")
