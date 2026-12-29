import io
import time


class DeadlineSocketReader(io.RawIOBase):

    def __init__(
        self,
        sock,
        deadline,
        inactivity_timeout,
        clock=time.monotonic
    ):
        super().__init__()
        self.sock = sock
        self.deadline = deadline
        self.inactivity_timeout = inactivity_timeout
        self.clock = clock

    def readable(self):
        return True

    def readinto(self, buffer):
        if self.closed:
            raise ValueError("I/O operation on closed reader")

        remaining = self.deadline - self.clock()

        if remaining <= 0:
            raise TimeoutError("Request deadline exceeded")

        previous_timeout = self.sock.gettimeout()

        try:
            self.sock.settimeout(
                min(self.inactivity_timeout, remaining)
            )

            received = self.sock.recv_into(buffer)

            if self.clock() >= self.deadline:
                raise TimeoutError("Request deadline exceeded")

            return received

        finally:
            self.sock.settimeout(previous_timeout)
