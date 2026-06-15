from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response

from app.config import settings
from app.core import database
from app.core.auth import current_user
from app.services import object_storage
from app.services.auth_service import SessionUser

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(user: SessionUser = Depends(current_user)) -> SessionUser:
    if user.user_id not in settings.admin_user_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required.")
    return user


@router.get("/export.csv")
def export_csv(_: SessionUser = Depends(require_admin)) -> Response:
    users = database.fetch_all(
        """
        SELECT user_id, display_name, created_at
        FROM users
        ORDER BY created_at DESC
        """
    )
    jobs = database.fetch_all(
        """
        SELECT
            job_id, user_id, prompt, status, error, created_at, updated_at,
            image_path, glb_path, quality_preset, image_object_key, glb_object_key
        FROM jobs
        ORDER BY created_at DESC
        """
    )

    buffer = StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "row_type",
            "user_id",
            "display_name",
            "user_created_at",
            "job_id",
            "prompt",
            "status",
            "quality_preset",
            "error",
            "job_created_at",
            "job_updated_at",
            "has_image",
            "has_glb",
        ],
    )
    writer.writeheader()

    for user in users:
        writer.writerow(
            {
                "row_type": "user",
                "user_id": user["user_id"],
                "display_name": user["display_name"],
                "user_created_at": user["created_at"],
            }
        )

    for job in jobs:
        writer.writerow(
            {
                "row_type": "job",
                "user_id": job["user_id"],
                "job_id": job["job_id"],
                "prompt": job["prompt"],
                "status": job["status"],
                "quality_preset": job["quality_preset"],
                "error": job["error"] or "",
                "job_created_at": job["created_at"],
                "job_updated_at": job["updated_at"],
                "has_image": Path(job["image_path"]).is_file()
                or object_storage.exists(job["image_object_key"]),
                "has_glb": Path(job["glb_path"]).is_file()
                or object_storage.exists(job["glb_object_key"]),
            }
        )

    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="prompt-to-3d-export.csv"'},
    )
