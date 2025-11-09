pip list | findstr "pywin32 watchdog"

Post-Installation Step (Important!)


After pip install pywin32, you need to run this command as Administrator:
python Scripts/pywin32_postinstall.py -install   <---------do directly in python scripts folders instead of venv scripts folder---------->   
This registers the COM objects and service framework needed for Windows services.

pywin32 
Provides Windows API access (win32serviceutil, win32service, win32event)

watchdog
File system monitoring library
Detects file creation, modification, deletion events


How to run program
# Install the service
python watch_folder.py install  (admin run from PS)

# Start the service
python watch_folder.py start

# Check status
python watch_folder.py status

# Stop the service
python watch_folder.py stop

# Uninstall (if needed)
python watch_folder.py remove


Testing#######
python watch_folder.py start  (admin run from PS)
echo '{"test": "data"}' > D:\RPA-Projects\python_watchfolder\WatchFolder\test.json
dir D:\RPA-Projects\python_watchfolder\Processed\
cat D:\RPA-Projects\python_watchfolder\logs\activity_log.txt
python watch_folder.py stop

