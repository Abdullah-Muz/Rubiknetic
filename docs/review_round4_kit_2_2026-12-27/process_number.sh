# one small process reads address 0 on purpose (no dump file: dumpable off); does the kernel's line carry the number that ps shows here?
/home/fwdev/.venvs/rubiknetic/bin/python -B -c "
import ctypes,os
print('number here',os.getpid(),flush=True); ctypes.CDLL(None).prctl(4,0,0,0,0); ctypes.string_at(0)"
echo "exit $?"; dmesg | grep -iE "segfault|python" | tail -2 | cut -c1-200
