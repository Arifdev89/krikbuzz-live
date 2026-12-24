from mimetypes import guess_type
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404


FRONTEND_DIR = (Path(settings.BASE_DIR) / "frontend_dist").resolve()


def frontend_app(request, path=""):
    target = (FRONTEND_DIR / path).resolve()

    if not target.is_relative_to(FRONTEND_DIR):
        raise Http404

    if path and target.is_file():
        return FileResponse(
            target.open("rb"),
            content_type=guess_type(str(target))[0] or "application/octet-stream",
        )

    if path and Path(path).suffix:
        raise Http404

    index_file = FRONTEND_DIR / "index.html"

    if not index_file.is_file():
        raise Http404

    return FileResponse(index_file.open("rb"), content_type="text/html")
