import os
import time
import subprocess
import sys
import re

# ==============================
# CONFIG
# ==============================
NAS_PATH = r"W:\testfile.bin"
NAS_DIR = r"W:\small_test"
NAS_HOST = "192.168.0.62"

# ==============================
# CONFIG
# ==============================
#NAS_PATH = r"c:\temp\testfile.bin"
#NAS_DIR = r"c:\temp\small_test"
#NAS_HOST = "192.168.0.62"

FILE_SIZE_MB = 500
CHUNK_SIZE = 1024 * 1024
SMALL_FILE_COUNT = 500
SMALL_FILE_SIZE_KB = 64

# ==============================
def log(msg):
    print(msg)
    sys.stdout.flush()

def human(speed):
    return f"{speed:.2f} MB/s"

# ==============================
# HEALTH CLASSIFIERS
# ==============================
def rate_latency(ms):
    if ms < 1:
        return "EXCELLENT"
    elif ms < 5:
        return "GOOD"
    elif ms < 10:
        return "OK"
    else:
        return "SLOW"

def rate_speed(mb):
    if mb > 100:
        return "EXCELLENT (maxing gigabit)"
    elif mb > 70:
        return "GOOD"
    elif mb > 40:
        return "OK"
    elif mb > 20:
        return "SLOW"
    else:
        return "PROBLEM"

def rate_small_files(fps):
    if fps > 500:
        return "EXCELLENT"
    elif fps > 200:
        return "GOOD"
    elif fps > 100:
        return "OK"
    elif fps > 50:
        return "SLOW"
    else:
        return "VERY SLOW (NAS limitation)"

# ==============================
# LATENCY
# ==============================
def test_latency():
    log("\n=== LATENCY TEST ===")
    result = subprocess.run(["ping", "-n", "5", NAS_HOST], capture_output=True, text=True)
    print(result.stdout)

    match = re.search(r"Average = (\d+)ms", result.stdout)
    if match:
        avg = int(match.group(1))
        log(f"Latency Avg: {avg} ms → {rate_latency(avg)}")
        return avg
    return None

# ==============================
# CREATE FILE
# ==============================
def create_test_file(path, size_mb):
    log(f"\nCreating {size_mb}MB test file...")
    total = size_mb * 1024 * 1024
    written = 0

    with open(path, "wb") as f:
        while written < total:
            chunk = os.urandom(min(CHUNK_SIZE, total - written))
            f.write(chunk)
            written += len(chunk)

            if written % (50 * 1024 * 1024) == 0:
                log(f"  Created {written // (1024*1024)} MB...")

# ==============================
# WRITE TEST
# ==============================
def write_test(local_file):
    log("\n=== WRITE TEST (PC → NAS) ===")

    start = time.time()
    transferred = 0
    total = os.path.getsize(local_file)

    with open(local_file, "rb") as src, open(NAS_PATH, "wb") as dst:
        while True:
            chunk = src.read(CHUNK_SIZE)
            if not chunk:
                break
            dst.write(chunk)
            transferred += len(chunk)

    elapsed = time.time() - start
    size_mb = total / (1024 * 1024)
    speed = size_mb / elapsed

    log(f"Write Speed: {human(speed)} → {rate_speed(speed)}")
    return speed

# ==============================
# READ TEST
# ==============================
def read_test():
    log("\n=== READ TEST (NAS → PC) ===")

    start = time.time()
    total = os.path.getsize(NAS_PATH)

    with open(NAS_PATH, "rb") as f:
        while f.read(CHUNK_SIZE):
            pass

    elapsed = time.time() - start
    size_mb = total / (1024 * 1024)
    speed = size_mb / elapsed

    log(f"Read Speed: {human(speed)} → {rate_speed(speed)}")
    return speed

# ==============================
# SMALL FILE TEST
# ==============================
def small_file_test():
    log("\n=== SMALL FILE TEST ===")

    os.makedirs(NAS_DIR, exist_ok=True)

    # WRITE
    start = time.time()
    for i in range(SMALL_FILE_COUNT):
        with open(os.path.join(NAS_DIR, f"file_{i}.bin"), "wb") as f:
            f.write(os.urandom(SMALL_FILE_SIZE_KB * 1024))
    write_time = time.time() - start

    # READ
    start = time.time()
    for i in range(SMALL_FILE_COUNT):
        with open(os.path.join(NAS_DIR, f"file_{i}.bin"), "rb") as f:
            while f.read(8192):
                pass
    read_time = time.time() - start

    write_fps = SMALL_FILE_COUNT / write_time
    read_fps = SMALL_FILE_COUNT / read_time

    log(f"Small Write: {write_fps:.2f} files/sec → {rate_small_files(write_fps)}")
    log(f"Small Read : {read_fps:.2f} files/sec → {rate_small_files(read_fps)}")

    return write_fps, read_fps

# ==============================
# ANALYSIS
# ==============================
def analyze(lat, write_spd, read_spd, small_write, small_read):
    log("\n=== HEALTH SUMMARY ===")

    if lat and lat > 10:
        log("⚠️ High latency → network or Wi-Fi issue")

    if write_spd < 40 or read_spd < 40:
        log("⚠️ Slow large file speeds → disk or network bottleneck")

    if small_read < 100:
        log("⚠️ Small file performance is poor → EXPECTED on EX2 Ultra")
        log("   → This will slow face recognition significantly")

    if write_spd > 80 and read_spd > 80 and small_read > 150:
        log("✅ System performing well")

# ==============================
# MAIN
# ==============================
def main():
    local_file = "local_test.bin"

    lat = test_latency()
    create_test_file(local_file, FILE_SIZE_MB)

    write_spd = write_test(local_file)
    read_spd = read_test()
    small_write, small_read = small_file_test()

    analyze(lat, write_spd, read_spd, small_write, small_read)

    log("\nCleaning up...")
    try:
        os.remove(local_file)
        os.remove(NAS_PATH)
    except:
        pass

    log("\n=== DONE ===")

if __name__ == "__main__":
    main()