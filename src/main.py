#!/usr/bin/env python3

from logging import getLogger

from core import get_headless_test_output
from gui import Application
from infrastructure import EventLogger
from infrastructure.config import Directory, Metadata
from infrastructure.migration import MigrationPipeline

if __name__ == "__main__":
    get_headless_test_output()
    
    Directory.setup_all_dirs()
    EventLogger.setup_logger()
    
    getLogger(__name__).info(f"{Metadata.APP_NAME} started (v{Metadata.VERSION})")
    
    MigrationPipeline.setup_meta_files()
    MigrationPipeline.handle_migration_process()
    
    app: Application = Application()
    app.run()