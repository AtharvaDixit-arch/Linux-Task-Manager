import os
import sys
import time
import shlex
import curses
import platform
import subprocess
import psutil

cpu_history = []
ram_history = []
net_history = []

last_net = psutil.net_io_counters()
last_disk = psutil.disk_io_counters()
last_time = time.monotonic()

sort_mode = "cpu"
search = ""

def graph(values):
    chars = "._-:=+*#"
    if not values:
        return ""
    maximum = max(max(values), 1)
    return "".join(chars[min(int(v / maximum * 7), 7)] for v in values)


def get_processes():
    processes = []

    for p in psutil.process_iter(
        ["pid", "name", "username", "status", "memory_percent"]
    ):
        try:
            processes.append({
                "pid": p.info["pid"],
                "name": p.info["name"] or "Unknown",
                "user": p.info["username"] or "?",
                "status": p.info["status"] or "?",
                "cpu": p.cpu_percent(),
                "ram": p.info["memory_percent"] or 0
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    if search:
        processes = [
            p for p in processes
            if search in p["name"].lower()
        ]

    processes.sort(
        key=lambda p: p[sort_mode],
        reverse=True
    )

    return processes


def draw(stdscr, processes, cpu, cores, ram, swap,
         disk, download, upload, read_speed, write_speed):

    stdscr.erase()
    height, width = stdscr.getmaxyx()

    def put(y, x, text):
        if 0 <= y < height and x < width:
            try:
                stdscr.addnstr(y, x, str(text), width - x - 1)
            except curses.error:
                pass

    put(0, 2, "========== LINUX TASK MANAGER ==========")

 
    put(2, 2, f"CPU: {cpu:.1f}%")
    put(3, 2, f"CPU CORES: {cores}")
    put(4, 2, f"RAM: {ram.percent:.1f}% "
        f"({ram.used // 1024**2} MB / {ram.total // 1024**2} MB)")
    put(5, 2, f"SWAP: {swap.percent:.1f}%")
    put(6, 2, f"DISK: {disk.percent:.1f}%")
    put(7, 2, f"NETWORK: DOWN {download:.1f} KB/s "
        f"UP {upload:.1f} KB/s")
    put(8, 2, f"DISK I/O: READ {read_speed:.1f} KB/s "
        f"WRITE {write_speed:.1f} KB/s")

 
    put(10, 2, "PERFORMANCE HISTORY")
    put(11, 2, "CPU : " + graph(cpu_history))
    put(12, 2, "RAM : " + graph(ram_history))
    put(13, 2, "NET : " + graph(net_history))

 
    uptime = int(time.time() - psutil.boot_time())
    hours, remainder = divmod(uptime, 3600)
    minutes = remainder // 60

    info = platform.freedesktop_os_release()
    put(15, 2, f"SYSTEM: {info.get('PRETTY_NAME', 'Linux')}")
    put(16, 2, f"KERNEL: {platform.release()}")
    put(17, 2, f"CPU: {platform.processor() or 'Unknown'}")
    put(18, 2, f"UPTIME: {hours}h {minutes}m")

 
    put(20, 2, f"RUNNING PROCESSES - SORTED BY {sort_mode.upper()}")
    put(21, 2, f"{'PID':<9}{'NAME':<22}{'CPU %':<10}{'RAM %':<10}{'USER':<15}")

    for i, p in enumerate(processes[:max(0, height - 25)]):
        put(22 + i, 2,
            f"{p['pid']:<9}{p['name'][:20]:<22}"
            f"{p['cpu']:<10.1f}{p['ram']:<10.1f}{p['user'][:13]:<15}")

    put(height - 3, 2,
        "UP/DOWN: Select  S: Sort  F: Search  K: Kill  N: Priority")
    put(height - 2, 2,
        "L: Launch  D: Details  C: Clear Search  Q: Quit")

    stdscr.refresh()


def get_input(stdscr, message):
    curses.echo()
    curses.curs_set(1)
    stdscr.addstr(curses.LINES - 1, 0, message)
    stdscr.clrtoeol()
    stdscr.refresh()

    value = stdscr.getstr().decode(errors="ignore")

    curses.noecho()
    curses.curs_set(0)
    return value.strip()


def main(stdscr):
    global last_net, last_disk, last_time, search, sort_mode

    curses.curs_set(0)
    stdscr.timeout(1000)

    psutil.cpu_percent()
    psutil.cpu_percent(percpu=True)

    selected = 0
    status = ""

    while True:
        now = time.monotonic()
        elapsed = max(now - last_time, 0.01)

        cpu = psutil.cpu_percent()
        cores = psutil.cpu_percent(percpu=True)

        ram = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk = psutil.disk_usage("/")

        net = psutil.net_io_counters()
        disk_io = psutil.disk_io_counters()

        download = (net.bytes_recv - last_net.bytes_recv) / elapsed / 1024
        upload = (net.bytes_sent - last_net.bytes_sent) / elapsed / 1024

        read_speed = (disk_io.read_bytes - last_disk.read_bytes) / elapsed / 1024
        write_speed = (disk_io.write_bytes - last_disk.write_bytes) / elapsed / 1024

        last_net, last_disk, last_time = net, disk_io, now

        cpu_history.append(cpu)
        ram_history.append(ram.percent)
        net_history.append(download + upload)

        cpu_history[:] = cpu_history[-35:]
        ram_history[:] = ram_history[-35:]
        net_history[:] = net_history[-35:]

        processes = get_processes()

        if processes:
            selected = min(selected, len(processes) - 1)
        else:
            selected = 0

        draw(stdscr, processes, cpu, cores, ram, swap,
             disk, download, upload, read_speed, write_speed)

        key = stdscr.getch()

        if key == ord("q"):
            break

        elif key == curses.KEY_UP:
            selected = max(0, selected - 1)

        elif key == curses.KEY_DOWN:
            selected = min(len(processes) - 1, selected + 1)

        elif key == ord("s"):
            sort_mode = "ram" if sort_mode == "cpu" else "cpu"

        elif key == ord("f"):
            search = get_input(stdscr, "Search process: ").lower()

        elif key == ord("c"):
            search = ""

        elif key == ord("k") and processes:
            p = processes[selected]
            if p["pid"] == os.getpid():
                status = "Cannot terminate Task Manager!"
            else:
                confirm = get_input(
                    stdscr, f"Kill {p['name']} PID {p['pid']}? (y/n): "
                )
                if confirm.lower() == "y":
                    try:
                        psutil.Process(p["pid"]).terminate()
                        status = "Termination requested."
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        status = "Could not terminate process."

        elif key == ord("n") and processes:
            p = processes[selected]
            value = get_input(stdscr, "New nice value (-20 to 19): ")
            try:
                value = int(value)
                if -20 <= value <= 19:
                    psutil.Process(p["pid"]).nice(value)
                    status = "Priority updated."
                else:
                    status = "Nice value must be -20 to 19."
            except (ValueError, psutil.NoSuchProcess, psutil.AccessDenied):
                status = "Invalid value or permission denied."

        elif key == ord("l"):
            command = get_input(stdscr, "Application command: ")
            try:
                subprocess.Popen(shlex.split(command), start_new_session=True)
                status = "Application launched."
            except Exception:
                status = "Could not launch application."

        elif key == ord("d") and processes:
            p = processes[selected]
            status = (
                f"PID:{p['pid']} {p['name']} | "
                f"USER:{p['user']} | STATUS:{p['status']}"
            )

        if status:
            stdscr.addnstr(
                curses.LINES - 1, 0, status,
                max(0, curses.COLS - 1)
            )
            stdscr.clrtoeol()
            stdscr.refresh()


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
