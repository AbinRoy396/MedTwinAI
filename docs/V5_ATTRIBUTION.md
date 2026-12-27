# Attribution and perturbation replay

[Aggregate results](../ai/evaluation/v5/attribution.json) use the five exposed V3.2 binary ParallelCNN development folds and original model 25 on the filtered PneumoniaMNIST validation split. Inputs and checkpoints are hash verified. No confirmation labels are required. From the project root in the existing PyTorch research environment, set the four variables below to local authorized source paths. Choose a new output path per replay.

~~~powershell
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
python -m unittest scripts.test_v5_attribution
python -m scripts.v5_attribution --ecg-data $EcgCache --ecg-models $FoldDirectory --cxr-data $PneumoniaArchive --cxr-model $CxrCheckpoint --out .\attribution-replay.json
~~~

Use signals.npz, the folder containing fold0.pt through fold4.pt, pneumoniamnist.npz and phase22_cxr.pt respectively. The command uses CUDA if available and falls back to CPU. Noise draws may differ by device. The logged seconds include model comparisons and attribution and exclude archive preparation and bootstrap summaries.

## Findings

The absolute logit change after removing the region with highest absolute integrated gradient mass exceeded the lowest region on average. For ECG leads the means were 0.748 versus 0.232, for ten equal time windows 0.544 versus 0.293, and for image tiles 3.906 versus 0.741. Zeroing can create implausible inputs. The measurements test sensitivity and cannot establish localization or causality.

Both models used 32 midpoint steps from zero. Mean cosine similarity under Gaussian noise with standard deviation 0.01 was 0.998 for ECG and 0.957 for images. Randomly initialized networks gave 0.002 and −0.002. The 95th percentile absolute logit reconstruction errors were 0.0041 and 0.0780. Mean Grad-CAM similarity under noise was 0.9995 with no blank clean maps. No reference localization masks were available.

Clipping the normalized waveform to ±1 flipped 427 of 1,447 decisions and raised false positives from 94 to 339. Masking two outer image pixels on each edge flipped 37 of 393 decisions. Misses fell from 14 to zero and false positives rose from six to 29. Mean absolute attribution mass on the border was 19%. This perturbation also changes contrast along the boundary. Neither experiment proves a shortcut or supports a preprocessing change. Intervals use 500 record bootstrap draws and cannot resolve unknown subject overlap. Diagnosis remains withheld.
