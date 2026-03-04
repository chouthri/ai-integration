"""Scheduler service for Celery Beat"""

import logging
from typing import Dict, Any
from celery.schedules import crontab, schedule
from app.database import execute_query
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def register_schedule(schedule_id: int):
    """Register or update a schedule in Celery Beat"""
    try:
        # Get schedule details
        query = """
            SELECT * FROM schedules
            WHERE schedule_id = :schedule_id AND enabled = 1
        """
        results = await execute_query(query, {"schedule_id": schedule_id})

        if not results:
            logger.warning(f"Schedule {schedule_id} not found or disabled")
            return

        schedule_data = results[0]

        # Build Celery schedule
        if schedule_data["SCHEDULE_TYPE"] == "cron":
            # Parse cron expression (format: minute hour day month day_of_week)
            cron_parts = schedule_data["CRON_EXPRESSION"].split()
            if len(cron_parts) == 5:
                celery_schedule = crontab(
                    minute=cron_parts[0],
                    hour=cron_parts[1],
                    day_of_month=cron_parts[2],
                    month_of_year=cron_parts[3],
                    day_of_week=cron_parts[4]
                )
            else:
                raise ValueError(f"Invalid cron expression: {schedule_data['CRON_EXPRESSION']}")

        elif schedule_data["SCHEDULE_TYPE"] == "interval":
            celery_schedule = schedule(run_every=schedule_data["INTERVAL_SECONDS"])
        else:
            raise ValueError(f"Unknown schedule type: {schedule_data['SCHEDULE_TYPE']}")

        # Register with Celery Beat
        task_name = f"schedule_{schedule_id}"
        celery_app.conf.beat_schedule[task_name] = {
            "task": "app.workers.workflow_executor.execute_scheduled_workflow",
            "schedule": celery_schedule,
            "args": (schedule_data["INTEGRATION_ID"],),
            "options": {
                "expires": 3600  # Task expires after 1 hour if not picked up
            }
        }

        logger.info(f"Registered schedule {schedule_id} with Celery Beat")

    except Exception as e:
        logger.error(f"Failed to register schedule: {e}")
        raise


async def unregister_schedule(schedule_id: int):
    """Unregister a schedule from Celery Beat"""
    try:
        task_name = f"schedule_{schedule_id}"

        if task_name in celery_app.conf.beat_schedule:
            del celery_app.conf.beat_schedule[task_name]
            logger.info(f"Unregistered schedule {schedule_id} from Celery Beat")
        else:
            logger.warning(f"Schedule {schedule_id} not found in Celery Beat")

    except Exception as e:
        logger.error(f"Failed to unregister schedule: {e}")
        raise


async def sync_all_schedules():
    """Sync all enabled schedules with Celery Beat"""
    try:
        # Get all enabled schedules
        query = "SELECT schedule_id FROM schedules WHERE enabled = 1"
        schedules = await execute_query(query)

        logger.info(f"Syncing {len(schedules)} enabled schedules")

        for schedule in schedules:
            await register_schedule(schedule["SCHEDULE_ID"])

        logger.info("Successfully synced all schedules")

    except Exception as e:
        logger.error(f"Failed to sync schedules: {e}")
        raise
