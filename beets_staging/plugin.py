"""
Beets plugin that adds a `staging` command.
Put this file into your beets plugins directory or add the package to PYTHONPATH
and add 'staging' to your beets config plugins list.
"""
from beets.plugins import BeetsPlugin
from beets.ui import Subcommand
import argparse
import subprocess
import os

from beets_staging import staging_scan

class StagingPlugin(BeetsPlugin):
    def __init__(self):
        super().__init__()
        cmd = Subcommand('staging', help='Scan folder and stage albums for web review')
        cmd.parser.add_argument('folder', help='Folder with album subfolders to scan')
        cmd.parser.add_argument('--db', help='Optional DB path', default=None)
        cmd.func = self.run_staging
        self.commands.append(cmd)

    def run_staging(self, lib, opts, args):
        folder = args[0]
        # Call the standalone scanner (same code). Use Python module form.
        # Running as a script is simpler if the module is installed.
        try:
            # If inside same env, call the staging scanner module
            import asyncio
            from beets_staging import staging_scan
            asyncio.run(staging_scan.scan_downloads(folder, db_path=opts.db))
        except Exception as e:
            self._log.error("Staging scan failed: %s", e)
