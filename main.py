
import ctypes
import struct
from ctypes import wintypes

# Windows API setup
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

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

FILE_MAP_READ = 0x0004
MEMORY_NAME = r"Global\HWiNFO_SENS_SM2"

READING_TYPES = {
    0: "None",
    1: "Temperature",
    2: "Voltage",
    3: "Fan",
    4: "Current",
    5: "Power",
    6: "Clock",
    7: "Usage",
    8: "Other"
}


def read_string(data, offset, length):
    raw = data[offset:offset + length]
    raw = raw.split(b"\0", 1)[0]
    return raw.decode("utf-8", errors="replace")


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
        # Decode header
        header = ctypes.string_at(view, 44)
        h = struct.unpack("<IIIqIIIIII", header)

        version = h[1]
        sensor_offset, sensor_size, sensor_count = h[4:7]
        reading_offset, reading_size, reading_count = h[7:10]

        if version < 2 or reading_size < 460:
            raise RuntimeError("Unexpected HWiNFO reading format")

        # Read sensor group names
        sensor_names = []

        for i in range(sensor_count):
            address = view + sensor_offset + i * sensor_size
            record = ctypes.string_at(address, sensor_size)

            name = read_string(record, 0x108, 128)
            sensor_names.append(name)

        # These are the groups we want to investigate first
        target_groups = {0, 1, 4, 7}

        print("HWiNFO Live Readings")
        print("====================")

        for i in range(reading_count):
            address = view + reading_offset + i * reading_size
            record = ctypes.string_at(address, reading_size)

            reading_type, sensor_index, reading_id = (
                struct.unpack_from("<III", record, 0)
            )

            if reading_type == 0:
                continue

            if sensor_index not in target_groups:
                continue

            label = read_string(record, 0x13C, 128)
            unit = read_string(record, 0x1BC, 16)

            value, minimum, maximum, average = (
                struct.unpack_from("<dddd", record, 0x11C)
            )

            sensor_name = sensor_names[sensor_index]
            type_name = READING_TYPES.get(
                reading_type, "Unknown"
            )

            print(f"\n[{sensor_name}]")
            print(f"  Label: {label}")
            print(f"  Type: {type_name}")
            print(f"  Current: {value} {unit}")
            print(f"  Min: {minimum} {unit}")
            print(f"  Max: {maximum} {unit}")
            print(f"  Average: {average} {unit}")
            print(f"  Reading ID: {reading_id}")

    finally:
        kernel32.UnmapViewOfFile(view)

finally:
    kernel32.CloseHandle(handle)
