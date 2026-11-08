#!/usr/bin/env python3
"""
R4 Report Cleanup Utility

Provides 30-day retention policy for local test reports.
Only cleans framework-generated reports directory.
Does not touch source code, YAML, or user files.
"""

import os
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path


class ReportCleaner:
    """Manages local test report retention with 30-day policy."""

    DEFAULT_RETENTION_DAYS = 30
    REPORTS_DIR = "reports"

    def __init__(self, base_path: str = "."):
        self.base_path = Path(base_path).resolve()
        self.reports_path = self.base_path / self.REPORTS_DIR

    def get_report_stats(self) -> dict:
        """Get statistics about current reports directory."""
        if not self.reports_path.exists():
            return {"exists": False, "total_size": 0, "file_count": 0, "dir_count": 0}

        total_size = 0
        file_count = 0
        dir_count = 0

        for root, dirs, files in os.walk(self.reports_path):
            dir_count += len(dirs)
            for f in files:
                file_count += 1
                total_size += os.path.getsize(os.path.join(root, f))

        return {
            "exists": True,
            "total_size": total_size,
            "file_count": file_count,
            "dir_count": dir_count,
            "size_mb": round(total_size / (1024 * 1024), 2)
        }

    def get_files_to_clean(self, retention_days: int = None) -> list:
        """Get list of files older than retention period."""
        if retention_days is None:
            retention_days = self.DEFAULT_RETENTION_DAYS

        cutoff_time = time.time() - (retention_days * 24 * 60 * 60)
        files_to_clean = []

        if not self.reports_path.exists():
            return files_to_clean

        for root, dirs, files in os.walk(self.reports_path):
            for f in files:
                full_path = os.path.join(root, f)
                if os.path.getmtime(full_path) < cutoff_time:
                    files_to_clean.append(full_path)

        return files_to_clean

    def clean_old_reports(self, retention_days: int = None, dry_run: bool = True) -> dict:
        """Clean reports older than retention period.

        Args:
            retention_days: Number of days to retain reports (default 30)
            dry_run: If True, only report what would be deleted without deleting

        Returns:
            Dictionary with cleanup statistics
        """
        if retention_days is None:
            retention_days = self.DEFAULT_RETENTION_DAYS

        files_to_clean = self.get_files_to_clean(retention_days)

        result = {
            "dry_run": dry_run,
            "retention_days": retention_days,
            "files_to_remove": len(files_to_clean),
            "bytes_to_remove": sum(os.path.getsize(f) for f in files_to_clean) if files_to_clean else 0,
            "removed_files": [],
            "errors": []
        }

        if not dry_run:
            for f in files_to_clean:
                try:
                    os.remove(f)
                    result["removed_files"].append(f)
                except Exception as e:
                    result["errors"].append((f, str(e)))

        return result

    def clean_all_reports(self, dry_run: bool = True) -> dict:
        """Clean all reports (entire reports directory).

        WARNING: This is a destructive operation. Use with caution.
        """
        result = {
            "dry_run": dry_run,
            "removed": False,
            "error": None
        }

        if not self.reports_path.exists():
            result["error"] = "Reports directory does not exist"
            return result

        stats = self.get_report_stats()

        if dry_run:
            result["would_remove"] = {
                "files": stats["file_count"],
                "dirs": stats["dir_count"],
                "bytes": stats["total_size"]
            }
        else:
            try:
                shutil.rmtree(self.reports_path)
                result["removed"] = True
                result["removed_stats"] = stats
            except Exception as e:
                result["error"] = str(e)

        return result


def main():
    """Command-line interface for report cleanup."""
    import argparse

    parser = argparse.ArgumentParser(description="Clean old test reports")
    parser.add_argument("--retention-days", type=int, default=30,
                        help="Number of days to retain reports (default: 30)")
    parser.add_argument("--clean", action="store_true",
                        help="Actually perform cleanup (default is dry-run)")
    parser.add_argument("--stats", action="store_true",
                        help="Show current report statistics")

    args = parser.parse_args()

    cleaner = ReportCleaner()

    if args.stats:
        stats = cleaner.get_report_stats()
        if stats["exists"]:
            print(f"Reports directory: {cleaner.reports_path}")
            print(f"Total size: {stats['size_mb']} MB ({stats['total_size']} bytes)")
            print(f"Files: {stats['file_count']}")
            print(f"Directories: {stats['dir_count']}")
        else:
            print("Reports directory does not exist")
        return

    # Get files to clean
    files_to_clean = cleaner.get_files_to_clean(args.retention_days)

    print(f"Report cleanup (retention: {args.retention_days} days)")
    print(f"Mode: {'DRY RUN' if not args.clean else 'LIVE CLEAN'}")
    print(f"Files older than {args.retention_days} days: {len(files_to_clean)}")

    if files_to_clean:
        total_bytes = sum(os.path.getsize(f) for f in files_to_clean)
        print(f"Total size: {total_bytes / (1024*1024):.2f} MB")

    if args.clean and files_to_clean:
        result = cleaner.clean_old_reports(args.retention_days, dry_run=False)
        print(f"\nRemoved {len(result['removed_files'])} files")
        if result['errors']:
            print(f"Errors: {len(result['errors'])}")
    elif not args.clean:
        print("\n(Dry run - no files were deleted)")
        print("Use --clean to actually remove old files")


if __name__ == "__main__":
    main()
