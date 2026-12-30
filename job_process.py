"""Own each job's child processes, including pytest grandchildren."""
import os
import signal
import subprocess
import time


def windows_job(process):
    import ctypes as c
    from ctypes import wintypes as w
    kernel=c.WinDLL("kernel32",use_last_error=True)
    create=kernel.CreateJobObjectW
    create.restype=w.HANDLE
    handle=create(None,None)
    if not handle:
        raise c.WinError(c.get_last_error())
    job=w.HANDLE(handle)
    if not kernel.AssignProcessToJobObject(job,w.HANDLE(int(process._handle))):
        error=c.get_last_error()
        kernel.CloseHandle(job)
        raise c.WinError(error)

    def stop():
        try:
            if not kernel.TerminateJobObject(job,1):
                raise c.WinError(c.get_last_error())
        finally:
            kernel.CloseHandle(job)
    return stop


def run_owned(command, folder, env, log, cancel):
    # The CLI waits for a byte so no worker starts before it joins the group.
    with subprocess.Popen(command+['--wait-start'],cwd=folder,env=env,stdin=subprocess.PIPE,
                          stdout=log,stderr=subprocess.STDOUT,start_new_session=os.name!='nt') as proc:
        try:
            stop=windows_job(proc) if os.name=='nt' else lambda: os.killpg(proc.pid,signal.SIGKILL)
        except OSError:
            proc.kill()
            raise
        try:
            proc.stdin.write(b'1')
            proc.stdin.close()
            deadline=time.monotonic()+1300
            while proc.poll() is None:
                if cancel.wait(.15):
                    return
                if time.monotonic()>deadline:
                    raise subprocess.TimeoutExpired(command,1300)
            if proc.returncode:
                raise subprocess.CalledProcessError(proc.returncode,command)
        finally:
            try:
                stop()
            except ProcessLookupError:
                pass
