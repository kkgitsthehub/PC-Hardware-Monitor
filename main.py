
import ctypes
import struct
from ctypes import wintypes

# Load Windows API
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Define Windows API functions
kernel32.OpenFileMappingW.argtypes = [
    wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR
]
kernel32.OpenFileMappingW.restype = wintypes.HANDLE

kernel32.MapViewOfFile.argtypes = [
    wintypes.HANDLE, wintypes.DWORD,
    wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t
]
kernel32.MapViewOfFile.restype = ctypes.c_void_p

kernel32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

# Configuration
FILE_MAP_READ = 0x0004
MEMORY_NAME = r"Global\HWiNFO_SENS_SM2"


def read_string(data, offset, length):
    raw = data[offset:offset + length]
    raw = raw.split(b"\0", 1)[0]
    return raw.decode("utf-8", errors="replace")


# Open shared memory
handle = kernel32.OpenFileMappingW(
    FILE_MAP_READ, False, MEMORY_NAME
)

if not handle:
    raise ctypes.WinError(ctypes.get_last_error())

try:
    view = kernel32.MapViewOfFile(
        handle, FILE_MAP_READ, 0, 0, 0
    )

    if not view:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        # Read header
        header = ctypes.string_at(view, 44)
        values = struct.unpack("<IIIqIIIIII", header)

        signature = values[0]
        version = values[1]
        sensor_offset = values[4]
        sensor_size = values[5]
        sensor_count = values[6]

        if signature.to_bytes(4, "little") != b"HWiS":
            raise RuntimeError("Invalid HWiNFO signature")

        if version < 2 or sensor_size < 392:
            raise RuntimeError(
                "This experiment expects HWiNFO format version 2"
            )

        print("HWiNFO Sensor Groups")
        print("====================")

        # Read each sensor record
        for i in range(sensor_count):

            record_address = (
                view + sensor_offset + i * sensor_size
            )

            record = ctypes.string_at(
                record_address, sensor_size
            )

            sensor_id, instance = struct.unpack_from(
                "<II", record, 0
            )

            original_name = read_string(record, 0x08, 128)
            user_name = read_string(record, 0x88, 128)
            utf8_name = read_string(record, 0x108, 128)

            print(f"\nSensor {i}")
            print("  ID:", sensor_id)
            print("  Instance:", instance)
            print("  Original name:", original_name)
            print("  User name:", user_name)
            print("  UTF-8 name:", utf8_name)

    finally:
        kernel32.UnmapViewOfFile(view)

finally:
    kernel32.CloseHandle(handle)
