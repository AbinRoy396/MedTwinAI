# Exposed pediatric imaging resolution stress

Test the pinned original research CNN 25 on the same 393 exposed PneumoniaMNIST validation images after deterministic downsampling to 14 and 21 pixels then bilinear restoration to 28, and one-pixel horizontal translations with replicated edge padding. This extends previous gamma and border tests with a prespecified spatial perturbation. No test-set tuning, candidate fitting or new medical scoring. Compare threshold .5 error burden, calibration, CPU/GPU parity and execution latency. Any change describes model sensitivity only.
