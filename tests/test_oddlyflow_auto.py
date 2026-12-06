import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from oddlyflow_auto.daily import PRESETS, choose_preset, validate_video
from oddlyflow_auto.youtube import schedule_for, upload


class DailyAutomationTests(unittest.TestCase):
    def test_daily_selection(self):
        day = dt.date(2026, 12, 7)
        self.assertIn(choose_preset(day), PRESETS)
        self.assertEqual(choose_preset(day), choose_preset(day))

    def test_schedule_is_taipei_1900(self):
        self.assertEqual(schedule_for(dt.date(2026, 12, 7)), "2026-12-07T11:00:00Z")

    def test_upload_blocked_without_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "manifest.json"
            path.write_text('{"day":"2026-12-07","status":"planned"}')
            with self.assertRaisesRegex(RuntimeError, "validation"):
                upload(path, dry_run=True)

    def test_video_validation_rejects_bad_metadata(self):
        with mock.patch("oddlyflow_auto.daily.subprocess.run") as run:
            run.return_value.stdout = '{"streams":[{"codec_type":"video","codec_name":"h264","width":720,"height":1280},{"codec_type":"audio","codec_name":"aac"}],"format":{"duration":"30"}}'
            with self.assertRaisesRegex(RuntimeError, "1080"):
                validate_video(Path("/tmp/fake.mp4"))


if __name__ == "__main__":
    unittest.main()
