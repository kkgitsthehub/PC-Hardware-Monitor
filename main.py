
import ctypes
import struct
from ctypes import wintypes

# Load Windows API
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Define Windows API function signatures
kernel32.OpenFileMappingW.argtypes = [
    wintypes.DWORD,
    wintypes.BOOL,
    wintypes.LPCWSTR
]
kernel32.OpenFileMappingW.restype = wintypes.HANDLE

kernel32.MapViewOfFile.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_size_t
]
kernel32.MapViewOfFile.restype = ctypes.c_void_p

kernel32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
kernel32.UnmapViewOfFile.restype = wintypes.BOOL

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

# Open HWiNFO shared memory
FILE_MAP_READ = 0x0004
memory_name = r"Global\HWiNFO_SENS_SM2"

handle = kernel32.OpenFileMappingW(
    FILE_MAP_READ, False, memory_name
)

if not handle:
    raise ctypes.WinError(ctypes.get_last_error())

try:
    # Map the shared memory into Python
    view = kernel32.MapViewOfFile(
        handle, FILE_MAP_READ, 0, 0, 0
    )

    if not view:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        # Copy the first 44 bytes (header)
        header = ctypes.string_at(view, 44)

        # Interpret the bytes using the header format
        values = struct.unpack("<IIIqIIIIII", header)

        signature = values[0]
        version = values[1]
        revision = values[2]
        poll_time = values[3]

        sensor_offset = values[4]
        sensor_size = values[5]
        sensor_count = values[6]

        reading_offset = values[7]
        reading_size = values[8]
        reading_count = values[9]

        print("HWiNFO Shared Memory Header")
        print("---------------------------")
        print("Signature:", signature.to_bytes(4, "little"))
        print("Version:", version)
        print("Revision:", revision)
        print("Last poll timestamp:", poll_time)

        print("\nSensor section")
        print("Offset:", sensor_offset)
        print("Element size:", sensor_size)
        print("Number of sensors:", sensor_count)

        print("\nReading section")
        print("Offset:", reading_offset)
        print("Element size:", reading_size)
        print("Number of readings:", reading_count)

    finally:
        kernel32.UnmapViewOfFile(view)

finally:
    kernel32.CloseHandle(handle)
