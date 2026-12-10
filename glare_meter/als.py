"""Read the Mac's built-in ambient light sensor (ALS).

Uses the private IOHIDEventSystemClient API through ctypes. Works on Apple Silicon
MacBooks, where the sensor is not exposed through public APIs.

usage: python als.py [n_samples]   -> prints space-separated readings (~lux)
Exit code 1 and prints nothing if no sensor is found.
"""
import ctypes
import ctypes.util
import sys
import time
from ctypes import c_double, c_int32, c_int64, c_void_p

ALS_EVENT = 12  # kIOHIDEventTypeAmbientLightSensor

iokit = ctypes.cdll.LoadLibrary(ctypes.util.find_library("IOKit"))
cf = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
iokit.IOHIDEventSystemClientCreate.restype = c_void_p
iokit.IOHIDEventSystemClientCreate.argtypes = [c_void_p]
iokit.IOHIDEventSystemClientCopyServices.restype = c_void_p
iokit.IOHIDEventSystemClientCopyServices.argtypes = [c_void_p]
iokit.IOHIDServiceClientCopyEvent.restype = c_void_p
iokit.IOHIDServiceClientCopyEvent.argtypes = [c_void_p, c_int64, c_int32, c_int64]
iokit.IOHIDEventGetFloatValue.restype = c_double
iokit.IOHIDEventGetFloatValue.argtypes = [c_void_p, c_int32]
cf.CFArrayGetCount.restype = c_int64
cf.CFArrayGetCount.argtypes = [c_void_p]
cf.CFArrayGetValueAtIndex.restype = c_void_p
cf.CFArrayGetValueAtIndex.argtypes = [c_void_p, c_int64]
cf.CFRelease.argtypes = [c_void_p]


def find_sensor():
    client = iokit.IOHIDEventSystemClientCreate(None)
    services = iokit.IOHIDEventSystemClientCopyServices(client)
    if not services:
        return None
    for i in range(cf.CFArrayGetCount(services)):
        svc = cf.CFArrayGetValueAtIndex(services, i)
        ev = iokit.IOHIDServiceClientCopyEvent(svc, ALS_EVENT, 0, 0)
        if ev:
            cf.CFRelease(ev)
            return svc
    return None


def read(svc):
    ev = iokit.IOHIDServiceClientCopyEvent(svc, ALS_EVENT, 0, 0)
    if not ev:
        return None
    value = iokit.IOHIDEventGetFloatValue(ev, ALS_EVENT << 16)
    cf.CFRelease(ev)
    return value


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    svc = find_sensor()
    if svc is None:
        sys.exit(1)
    values = []
    for _ in range(n):
        v = read(svc)
        if v is not None:
            values.append(v)
        time.sleep(0.3)
    print(" ".join(f"{v:.1f}" for v in values))


if __name__ == "__main__":
    main()
