from threading import Thread
from time import time


class PropagatingThread(Thread):


    def start(self) -> None:
        self.start_time = time()

        return super().start()

    def run(self):
        self.exc = None
        try:
            self.ret = self._target(*self._args, **self._kwargs)
        except BaseException as e:
            self.exc = e

    def join(self, timeout=None):
        super(PropagatingThread, self).join(timeout)
        if self.is_alive():
            return None
        if self.exc is not None:
            raise self.exc
        return self.ret

    def get_time_from_start(self):

        return time() - self.start_time
