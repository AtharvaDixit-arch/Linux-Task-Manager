# Linux Task Manager

A terminal-based Linux System Monitor and Task Manager built using Python.

## Features

- Real-time CPU usage monitoring
- RAM and Swap usage monitoring
- Disk usage monitoring
- Network upload and download speeds
- Disk read/write speeds
- CPU usage per core
- Live performance graphs
- Running process list
- Sort processes by CPU or RAM usage
- Search for processes
- View detailed process information
- Terminate processes
- Change process priority (Nice value)
- Launch applications
- System information and uptime

## Technologies Used

- Python 3
- psutil
- curses
- subprocess
- Linux terminal

## Installation

Install the required Python library:

```bash
python3 -m pip install psutil
```

## How to Run

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/Linux-Task-Manager.git
```

Navigate to the project directory:

```bash
cd Linux-Task-Manager
```

Run the program:

```bash
python3 linux_task_manager.py
```

## Keyboard Shortcuts

| Key | Function |
|---|---|
| Up / Down | Select process |
| S | Change sorting |
| F | Search process |
| C | Clear search |
| K | Terminate selected process |
| N | Change process priority |
| L | Launch application |
| D | View process details |
| Q | Quit |

## Requirements

- Linux operating system
- Python 3
- psutil library
- Terminal with curses support

## Author

Atharva Dixit

## License

This project is available under the MIT License.
