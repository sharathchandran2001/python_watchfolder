import win32serviceutil
import win32service
import win32event
import servicemanager
import time
import os
import sys
import shutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime
import threading
from logging.handlers import RotatingFileHandler
import logging

# Add virtual environment to path if running as service
if hasattr(sys, 'frozen'):
    venv_path = r"D:\RPA-Projects\venv_generic\Lib\site-packages"
    if venv_path not in sys.path:
        sys.path.insert(0, venv_path)

WATCH_FOLDER = r"D:\RPA-Projects\python_watchfolder\WatchFolder"
PROCESSED_FOLDER = r"D:\RPA-Projects\python_watchfolder\Processed"
LOG_FILE = r"D:\RPA-Projects\python_watchfolder\logs\activity_log.txt"
MAX_LOG_SIZE = 10 * 1024 * 1024  # 10 MB
BACKUP_COUNT = 5  # Keep 5 old log files

class JsonFileHandler(FileSystemEventHandler):
    def __init__(self, logger):
        super().__init__()
        self.lock = threading.Lock()
        self.logger = logger
    
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".json"):
            with self.lock:
                try:
                    file_name = os.path.basename(event.src_path)
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Small delay to ensure file write is complete
                    time.sleep(0.5)
                    
                    # Check if file still exists (might have been moved by another process)
                    if not os.path.exists(event.src_path):
                        self.logger.warning(f"[{timestamp}] File no longer exists: {file_name}")
                        return
                    
                    # Move file to processed folder
                    destination = os.path.join(PROCESSED_FOLDER, file_name)
                    
                    # Handle duplicate filenames
                    if os.path.exists(destination):
                        base_name, extension = os.path.splitext(file_name)
                        counter = 1
                        while os.path.exists(destination):
                            new_name = f"{base_name}_{counter}{extension}"
                            destination = os.path.join(PROCESSED_FOLDER, new_name)
                            counter += 1
                        file_name = os.path.basename(destination)
                    
                    shutil.move(event.src_path, destination)
                    
                    message = f"[{timestamp}] File processed and moved: {file_name}"
                    self.logger.info(message)
                    
                except PermissionError as e:
                    self.logger.error(f"[{timestamp}] Permission denied moving {file_name}: {str(e)}")
                except Exception as e:
                    self.logger.error(f"[{timestamp}] Error processing {file_name}: {str(e)}")

class DragonWatcherService(win32serviceutil.ServiceFramework):
    _svc_name_ = "DragonFileWatcher"
    _svc_display_name_ = "Dragon File Watcher Service"
    _svc_description_ = "Monitors a folder and logs new JSON files (the Dragon way 🐉)."
    
    # Enable auto-start on system boot
    _svc_start_type_ = win32service.SERVICE_AUTO_START
    
    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.observer = None
        self.running = True
        self.logger = None
    
    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.stop_event)
        self.running = False
        
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=5)
            self.observer = None
        
        # Clean up logger handlers
        if self.logger:
            for handler in self.logger.handlers[:]:
                handler.close()
                self.logger.removeHandler(handler)
        
        self.ReportServiceStatus(win32service.SERVICE_STOPPED)
    
    def SvcDoRun(self):
        try:
            servicemanager.LogInfoMsg("Dragon File Watcher Service started.")
            self.main()
        except Exception as e:
            servicemanager.LogErrorMsg(f"Service failed to start: {str(e)}")
            import traceback
            servicemanager.LogErrorMsg(traceback.format_exc())
    
    def main(self):
        # Create necessary folders
        os.makedirs(WATCH_FOLDER, exist_ok=True)
        os.makedirs(PROCESSED_FOLDER, exist_ok=True)
        
        # Setup rotating log handler
        self.logger = logging.getLogger('DragonWatcher')
        self.logger.setLevel(logging.INFO)
        
        handler = RotatingFileHandler(
            LOG_FILE, 
            maxBytes=MAX_LOG_SIZE, 
            backupCount=BACKUP_COUNT
        )
        formatter = logging.Formatter('%(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        
        self.logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Service started - Watching: {WATCH_FOLDER}")
        
        event_handler = JsonFileHandler(self.logger)
        self.observer = Observer()
        self.observer.schedule(event_handler, WATCH_FOLDER, recursive=False)
        self.observer.start()
        
        while self.running:
            if win32event.WaitForSingleObject(self.stop_event, 2000) == win32event.WAIT_OBJECT_0:
                break
        
        self.observer.stop()
        self.observer.join()
        
        self.logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Service stopped")

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(DragonWatcherService)