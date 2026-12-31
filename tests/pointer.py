"""Hold a virtual pointer on the isolated test seat while swaymsg clicks."""
import os
import socket
import struct
import time

sock = socket.socket(socket.AF_UNIX)
sock.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"]))
stream = sock.makefile("rb")


def send(obj, op, data):
    sock.sendall(struct.pack("=IHH", obj, op, 8 + len(data)) + data)


send(1, 1, struct.pack("=I", 2))  # wl_display.get_registry
while True:
    obj, op, size = struct.unpack("=IHH", stream.read(8))
    data = stream.read(size - 8)
    if obj == 2 and op == 0 and data[8:].startswith(b"zwlr_virtual_pointer_manager_v1\0"):
        send(2, 0, data[:-4] + struct.pack("=II", 1, 3))  # bind
        send(3, 0, struct.pack("=II", 0, 4))  # create_virtual_pointer
        time.sleep(30)
        break
