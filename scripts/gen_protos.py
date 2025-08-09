import os, sys, subprocess, pathlib

PROTO_DIR = pathlib.Path(__file__).resolve().parent.parent / "protos"
OUT_DIR = PROTO_DIR

FILES = [f for f in os.listdir(PROTO_DIR) if f.endswith('.proto')]

if not FILES:
    print("No proto files found")
    sys.exit(0)

cmd = [sys.executable, '-m', 'grpc_tools.protoc', f'-I{PROTO_DIR}'] + [
    f'--python_out={OUT_DIR}', f'--grpc_python_out={OUT_DIR}'
] + FILES
print("Running:", ' '.join(cmd))
subprocess.check_call(cmd, cwd=PROTO_DIR)
print("Done.")
