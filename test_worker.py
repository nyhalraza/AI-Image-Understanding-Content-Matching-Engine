import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage
import worker
from scripts.inspect_image import ImageMetadata


class RecoveryTest(unittest.TestCase):
    def test_embedding_retry_reuses_saved_classification(self):
        metadata = ImageMetadata(subject="red fox",category="animal",attributes=["orange fur"],
                                 caption="A red fox.",confidence=0.9)
        with tempfile.TemporaryDirectory() as folder, patch.object(storage, "STATE", Path(folder)), \
                patch.object(worker, "VISION", "test-model"), \
                patch.object(worker, "inspect_image", return_value=metadata) as vision, \
                patch.object(worker, "embedding", side_effect=[TimeoutError(), json.dumps([1.0])]):
            storage.initialize("one")
            storage.initialize("two")
            with storage.database("one") as db:
                storage.new_job(db,"images",["photo"])
            worker.run_one("one")
            worker.run_one("one")
            vision.assert_called_once()
            with storage.database("one") as db:
                row = db.execute("SELECT state,attempts FROM items").fetchone()
                self.assertEqual(tuple(row), ("done",2))
                self.assertEqual(db.execute("SELECT count(*) FROM calls WHERE status='failed'").fetchone()[0],1)
            with storage.database("two") as db:
                self.assertEqual(db.execute("SELECT count(*) FROM images").fetchone()[0],0)
