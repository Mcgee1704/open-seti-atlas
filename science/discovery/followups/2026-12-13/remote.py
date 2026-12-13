"""Retry transient connections at the same archive position, preserving ETag checks."""

import http.client
from parkes import ArchiveFile


class ResilientArchive(ArchiveFile):
    def readinto(self, buffer):
        start = self.pos
        for attempt in range(4):
            try:
                return super().readinto(buffer)
            except (TimeoutError, ConnectionError, http.client.HTTPException):
                self.conn.close()
                self.pos = start
                if attempt == 3:
                    raise
