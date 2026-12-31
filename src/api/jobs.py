import subprocess
import sys
import threading

from settings import PROJECT_ROOT

lock = threading.Lock()
job = {"name": "", "tab": "", "output": [], "process": None, "reader": None}


def is_running():
    return job["reader"] is not None and job["reader"].is_alive()


def has_failed(tab):
    return (
        job["tab"] == tab
        and not is_running()
        and job["process"].returncode != 0
    )


def read_output(process, output):
    for line in process.stdout:
        output.append(line)
    process.wait()


def start_job(name, tab, script):
    # One script runs at a time, all of them work on the same files
    with lock:
        if is_running():
            return False

        process = subprocess.Popen(
            [
                sys.executable,
                "-u",
                "-X",
                "utf8",
                str(PROJECT_ROOT / "scripts" / script),
            ],
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        output = []
        reader = threading.Thread(
            target=read_output, args=(process, output), daemon=True
        )
        reader.start()
        job.update(
            name=name,
            tab=tab,
            output=output,
            process=process,
            reader=reader,
        )
    return True


def job_report():
    if is_running():
        return f"{job['name']}: running", "".join(job["output"][-5:])
    if job["process"].returncode:
        return f"{job['name']}: failed", "".join(job["output"])
    return f"{job['name']}: finished", "".join(job["output"][-5:])


def forget_job():
    job.update(name="", tab="", output=[], process=None, reader=None)
