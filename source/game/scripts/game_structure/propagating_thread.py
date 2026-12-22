from concurrent.futures import Future
from threading import Thread
from time import time


class PropagatingThread(Thread):
    """Thread that catched any exceptions and re-raised them when .join is called.
    Heavily barrowed from https://stackoverflow.com/questions/2829329/catch-a-threads-exception-in-the-caller-thread
    """
    # Wilder Worlds behavior:
    # A worker whose result or exception is available when it finishes.
    # 
    # The original LifeGen implementation credited the PropagatingThread example
    # by ArtOfWarfare and other Stack Overflow community contributors:
    # https://stackoverflow.com/a/31614591
    # Wilder Worlds replaced that implementation with a Future-backed worker.

    def __init__(self, group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None):
        self._completion = Future()
        super().__init__(group=group, target=self._complete, name=name,
                         args=(target, args, kwargs), daemon=daemon)

    def _complete(self, target, args, kwargs):
        try:
            value = target(*args, **(kwargs or {})) if target is not None else None
        except BaseException as error:
            self._completion.set_exception(error)
        else:
            self._completion.set_result(value)

    def start(self):
        self.start_time = time()
        return super().start()

    def join(self, timeout=None):
        super().join(timeout)
        if self.is_alive():
            return None
        return self._completion.result()

    def get_time_from_start(self):
        """Returns the time since the tread started"""
        return time() - self.start_time
