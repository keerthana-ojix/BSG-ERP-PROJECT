import mimetypes
import os
from functools import lru_cache
from pathlib import Path

import gridfs
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.http import Http404, HttpResponse
from pymongo import MongoClient


@lru_cache(maxsize=1)
def _get_gridfs_bucket():
    uri = settings.DATABASES['default']['HOST'] or os.environ.get('MONGODB_URI', '')
    db_name = settings.DATABASES['default']['NAME'] or os.environ.get('MONGODB_DB_NAME', 'bsg_karnataka_erp')
    client = MongoClient(uri)
    return gridfs.GridFSBucket(client[db_name], bucket_name='media_files')


class MongoGridFSStorage(Storage):
    """Stores uploaded media files in MongoDB GridFS so they persist across Vercel serverless instances."""

    def _normalize(self, name):
        return name.replace('\\', '/').lstrip('/')

    def _open(self, name, mode='rb'):
        norm = self._normalize(name)
        bucket = _get_gridfs_bucket()
        try:
            stream = bucket.open_download_stream_by_name(norm)
            return ContentFile(stream.read(), name=norm)
        except gridfs.errors.NoFile as exc:
            local_path = Path(settings.MEDIA_ROOT) / norm
            if local_path.is_file():
                return ContentFile(local_path.read_bytes(), name=norm)
            raise FileNotFoundError(norm) from exc

    def _save(self, name, content):
        norm = self._normalize(name)
        bucket = _get_gridfs_bucket()
        content.seek(0)
        data = content.read()
        ctype, _ = mimetypes.guess_type(norm)
        bucket.upload_from_stream(
            norm,
            data,
            metadata={'content_type': ctype or 'application/octet-stream'},
        )
        return norm

    def exists(self, name):
        norm = self._normalize(name)
        bucket = _get_gridfs_bucket()
        return bucket.find({'filename': norm}).limit(1).count() > 0 if hasattr(bucket.find({'filename': norm}).limit(1), 'count') else any(bucket.find({'filename': norm}).limit(1))

    def delete(self, name):
        norm = self._normalize(name)
        bucket = _get_gridfs_bucket()
        for f in bucket.find({'filename': norm}):
            bucket.delete(f._id)

    def size(self, name):
        norm = self._normalize(name)
        bucket = _get_gridfs_bucket()
        for f in bucket.find({'filename': norm}).limit(1):
            return f.length
        local_path = Path(settings.MEDIA_ROOT) / norm
        if local_path.is_file():
            return local_path.stat().st_size
        return 0

    def url(self, name):
        return f"{settings.MEDIA_URL}{self._normalize(name)}"


def serve_media(request, path):
    norm = path.replace('\\', '/').lstrip('/')
    bucket = _get_gridfs_bucket()
    data = None
    content_type = None
    try:
        stream = bucket.open_download_stream_by_name(norm)
        data = stream.read()
        if stream.metadata:
            content_type = stream.metadata.get('content_type')
    except gridfs.errors.NoFile:
        local_path = Path(settings.MEDIA_ROOT) / norm
        if local_path.is_file():
            data = local_path.read_bytes()

    if data is None:
        raise Http404('Media file not found.')

    if not content_type:
        content_type, _ = mimetypes.guess_type(norm)
    response = HttpResponse(data, content_type=content_type or 'application/octet-stream')
    response['Content-Disposition'] = f'inline; filename="{os.path.basename(norm)}"'
    response['Cache-Control'] = 'public, max-age=86400'
    return response
