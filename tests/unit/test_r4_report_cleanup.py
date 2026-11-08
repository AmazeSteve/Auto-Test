"""
R4 Report Cleanup Tests

Tests the 30-day retention policy for local test reports.
"""

import os
import tempfile
import time
from pathlib import Path

import sys
sys.path.insert(0, '.')
from utils.report_cleanup import ReportCleaner


class TestReportCleaner:
    """Tests for report cleanup utility."""

    def test_get_report_stats_existing(self):
        """Test getting stats for existing reports directory."""
        cleaner = ReportCleaner()
        stats = cleaner.get_report_stats()

        # Reports directory exists in this project
        assert stats["exists"] is True
        assert stats["file_count"] > 0
        assert stats["total_size"] > 0

    def test_get_report_stats_nonexistent(self):
        """Test getting stats for nonexistent directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            cleaner = ReportCleaner(tmpdir)
            stats = cleaner.get_report_stats()
            # reports subdir doesn't exist yet
            assert stats["exists"] is False
            assert stats["file_count"] == 0

    def test_get_files_to_clean_cutoff(self):
        """Test file age cutoff logic."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create reports directory
            reports_dir = Path(tmpdir) / "reports"
            reports_dir.mkdir()

            # Create an old file (35 days old)
            old_file = reports_dir / "old_report.json"
            old_file.write_text('{"test": "data"}')
            # Set modification time to 35 days ago
            old_time = time.time() - (35 * 24 * 60 * 60)
            os.utime(old_file, (old_time, old_time))

            # Create a new file (5 days old)
            new_file = reports_dir / "new_report.json"
            new_file.write_text('{"test": "data"}')
            new_time = time.time() - (5 * 24 * 60 * 60)
            os.utime(new_file, (new_time, new_time))

            cleaner = ReportCleaner(tmpdir)
            files_to_clean = cleaner.get_files_to_clean(30)

            # Only old file should be in list
            assert len(files_to_clean) == 1
            assert old_file.name in files_to_clean[0]

    def test_clean_old_reports_dry_run(self):
        """Test dry run doesn't delete files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create reports directory
            reports_dir = Path(tmpdir) / "reports"
            reports_dir.mkdir()

            # Create an old file
            old_file = reports_dir / "old_report.json"
            old_file.write_text('{"test": "data"}')
            old_time = time.time() - (35 * 24 * 60 * 60)
            os.utime(old_file, (old_time, old_time))

            cleaner = ReportCleaner(tmpdir)
            result = cleaner.clean_old_reports(30, dry_run=True)

            # Should report file to remove
            assert result["dry_run"] is True
            assert result["files_to_remove"] == 1
            # File should still exist
            assert old_file.exists()

    def test_clean_old_reports_live(self):
        """Test live cleanup actually deletes files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create reports directory
            reports_dir = Path(tmpdir) / "reports"
            reports_dir.mkdir()

            # Create an old file
            old_file = reports_dir / "old_report.json"
            old_file.write_text('{"test": "data"}')
            old_time = time.time() - (35 * 24 * 60 * 60)
            os.utime(old_file, (old_time, old_time))

            cleaner = ReportCleaner(tmpdir)
            result = cleaner.clean_old_reports(30, dry_run=False)

            # Should have removed file
            assert result["dry_run"] is False
            assert result["files_to_remove"] == 1
            assert len(result["removed_files"]) == 1
            # File should be gone
            assert not old_file.exists()

    def test_clean_all_reports_dry_run(self):
        """Test clean all with dry run."""
        cleaner = ReportCleaner()
        result = cleaner.clean_all_reports(dry_run=True)

        # Should show what would be removed
        assert result["dry_run"] is True
        assert "would_remove" in result
        # Files should still exist
        assert cleaner.reports_path.exists()

    def test_no_source_code_deletion(self):
        """Verify cleanup only targets reports directory."""
        cleaner = ReportCleaner()
        base_path = cleaner.base_path

        # Check that base path contains non-report files
        non_report_items = []
        for item in base_path.iterdir():
            if item.name != cleaner.REPORTS_DIR:
                non_report_items.append(item.name)

        # There should be source code, configs, etc.
        assert len(non_report_items) > 0

        # Cleanup should never touch these
        files_to_clean = cleaner.get_files_to_clean(0)  # Even with 0 retention
        for f in files_to_clean:
            assert cleaner.REPORTS_DIR in f
