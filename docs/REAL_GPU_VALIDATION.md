# Real hardware GPU validation

This is an optional OpenCL compute proof, not a native Blood GPU backend or a claim that a GPU has already run it. It keeps exact signed INT8 multiplication and accumulation in 64-bit integers, including negative extrema, padded rows, tails and lengths beyond one 32-bit partial block. Each GPU workgroup owns one output row. The exact input bound is floor(INT64_MAX / 16384); every partial sum also fits.

The test rejects CPU OpenCL devices and known software renderers. It compares every output with independent Python integers and a Blood CPU executable; queue event time and allocation/transfer/kernel/readback time are printed separately. It is not a fair optimized-C GPU speed comparison. The CPU-only model option is never a hardware pass.

## Run on an authorized GPU machine

Install a vendor OpenCL driver/ICD and the Python dependencies `numpy` and `pyopencl` in your usual virtual environment. Use a verified Blood compiler from the project. On Linux, from a clean Enhanced-Blood checkout:

```sh
bash scripts/apply-patches.sh
mkdir -p build
bash scripts/build-probe.sh upstream benchmarks/gpu_exact_probe.blood gpuintproof "$PWD/build/gpu-blood" blas
python3 tests/gpu_exact_opencl.py --blood "$PWD/build/gpu-blood"
```

Alternatively register an isolated Linux runner with the labels `self-hosted, linux, blood-gpu`, prepare those dependencies, and manually dispatch the real GPU proof workflow from a trusted commit. Do not allow fork PRs on that runner or put private credentials on it. No paid GPU resources or self-hosted runner were provisioned.

A passing run proves only this OpenCL kernel on the device/driver printed by the test. Vulkan, CUDA, Metal, Direct3D, GPU FFT/heat kernels and a native Blood GPU provider remain different implementation/validation tasks.
