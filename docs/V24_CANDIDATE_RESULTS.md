# Development estimates

Each comparison uses matched development inputs. ECG performance includes offline quality failures. [Conditional intervals and calibration](../ai/evaluation/v24/).

Task | Condition | Arm | Accuracy | Sensitivity | Specificity | ROC area | AP | Brier | FN | FP | Paired p
---|---|---|---|---|---|---|---|---|---|---|---
image | control | clean | 0.9364 | 0.9667 | 0.8387 | 0.9861 | 0.9958 | 0.0418 | 10 | 15 | -
image | control | black | 0.7634 | 1.0 | 0.0 | 0.9469 | 0.983 | 0.236 | 0 | 93 | -
image | control | shuffled | 0.8931 | 0.9433 | 0.7312 | 0.9303 | 0.9764 | 0.0884 | 17 | 25 | -
image | control | jpeg | 0.9466 | 0.9733 | 0.8602 | 0.9843 | 0.9951 | 0.0425 | 8 | 13 | -
image | control | resized | 0.9389 | 0.9733 | 0.828 | 0.9876 | 0.9962 | 0.0417 | 8 | 16 | -
image | masked | clean | 0.9364 | 0.96 | 0.8602 | 0.9854 | 0.9955 | 0.0419 | 12 | 13 | 1
image | masked | black | 0.9313 | 0.9567 | 0.8495 | 0.9816 | 0.9946 | 0.0501 | 13 | 14 | 1.07e-12
image | masked | shuffled | 0.9313 | 0.9567 | 0.8495 | 0.9794 | 0.9938 | 0.0487 | 13 | 14 | 0.0135
image | masked | jpeg | 0.9415 | 0.96 | 0.8817 | 0.9834 | 0.9948 | 0.0428 | 12 | 11 | 0.754
image | masked | resized | 0.9389 | 0.9667 | 0.8495 | 0.987 | 0.996 | 0.0415 | 10 | 14 | 1
image | normalized | clean | 0.944 | 0.9667 | 0.871 | 0.984 | 0.995 | 0.0444 | 10 | 12 | 0.581
image | normalized | black | 0.7634 | 1.0 | 0.0 | 0.9629 | 0.9884 | 0.2354 | 0 | 93 | 1
image | normalized | shuffled | 0.888 | 0.9333 | 0.7419 | 0.9304 | 0.9763 | 0.0874 | 20 | 24 | 0.791
image | normalized | jpeg | 0.9338 | 0.96 | 0.8495 | 0.9809 | 0.9939 | 0.0494 | 12 | 14 | 0.227
image | normalized | resized | 0.9389 | 0.97 | 0.8387 | 0.9863 | 0.9957 | 0.0419 | 9 | 15 | 1
image | interior | clean | 0.9262 | 0.9567 | 0.828 | 0.9821 | 0.9947 | 0.0494 | 13 | 16 | 0.424
image | interior | black | 0.9262 | 0.9567 | 0.828 | 0.9821 | 0.9947 | 0.0494 | 13 | 16 | 3.18e-12
image | interior | shuffled | 0.9262 | 0.9567 | 0.828 | 0.9821 | 0.9947 | 0.0494 | 13 | 16 | 0.047
image | interior | jpeg | 0.9338 | 0.96 | 0.8495 | 0.9815 | 0.9944 | 0.0461 | 12 | 14 | 0.267
image | interior | resized | 0.9288 | 0.9633 | 0.8172 | 0.9841 | 0.9952 | 0.0479 | 11 | 17 | 0.219
ecg | clean | control | 0.8169 | 0.8646 | 0.7779 | 0.8987 | 0.8863 | 0.1237 | 88 | 177 | -
ecg | clean | moderate | 0.812 | 0.8708 | 0.7641 | 0.8955 | 0.8825 | 0.1258 | 84 | 188 | 0.337
ecg | avr | control | 0.4499 | 1.0 | 0.0013 | 0.8179 | 0.7766 | 0.5085 | 0 | 796 | -
ecg | avr | moderate | 0.557 | 0.9831 | 0.2095 | 0.877 | 0.8535 | 0.2218 | 11 | 630 | 1.09e-36
ecg | noise | control | 0.7775 | 0.9 | 0.6775 | 0.885 | 0.8672 | 0.1362 | 65 | 257 | -
ecg | noise | moderate | 0.7733 | 0.9046 | 0.6662 | 0.8837 | 0.8657 | 0.1371 | 62 | 266 | 0.471
ecg | drift | control | 0.8169 | 0.8692 | 0.7742 | 0.8987 | 0.8862 | 0.1238 | 85 | 180 | -
ecg | drift | moderate | 0.8148 | 0.8785 | 0.7629 | 0.8955 | 0.8822 | 0.1259 | 79 | 189 | 0.736
ecg | clipped | control | 0.8231 | 0.7123 | 0.9134 | 0.8929 | 0.8887 | 0.1483 | 187 | 69 | -
ecg | clipped | moderate | 0.8203 | 0.7538 | 0.8745 | 0.8959 | 0.8884 | 0.1388 | 160 | 100 | 0.744
ecg | resampled | control | 0.8196 | 0.8646 | 0.7829 | 0.9 | 0.887 | 0.1228 | 88 | 173 | -
ecg | resampled | moderate | 0.8203 | 0.8723 | 0.7779 | 0.8967 | 0.8832 | 0.1249 | 83 | 177 | 1
ckd | control | overall | 0.9869 | 0.9931 | 0.9762 | 0.9998 | 0.9999 | 0.0073 | 1 | 2 | 1
ckd | median | overall | 0.9956 | 1.0 | 0.9881 | 1.0 | 1.0 | 0.0052 | 0 | 1 | 0.5
diabetes | control | overall | 0.7778 | 0.5721 | 0.888 | 0.8399 | 0.7196 | 0.1534 | 86 | 42 | 1
diabetes | median | overall | 0.7778 | 0.5622 | 0.8933 | 0.8395 | 0.7162 | 0.1533 | 88 | 40 | 1
heart | control | overall | 0.8317 | 0.777 | 0.878 | 0.8974 | 0.8914 | 0.1251 | 31 | 20 | 1
heart | median | overall | 0.8383 | 0.777 | 0.8902 | 0.902 | 0.895 | 0.1211 | 31 | 18 | 0.5
liver | control | overall | 0.6966 | 0.9561 | 0.0737 | 0.7219 | 0.8765 | 0.1842 | 10 | 88 | 1
liver | median | overall | 0.6997 | 0.943 | 0.1158 | 0.7249 | 0.8776 | 0.1814 | 13 | 84 | 1
stroke | control | overall | 0.9638 | 0.0 | 1.0 | 0.7817 | 0.0944 | 0.0338 | 119 | 0 | 1
stroke | median | overall | 0.9638 | 0.0 | 1.0 | 0.781 | 0.0947 | 0.0338 | 119 | 0 | 1
stroke | no_age | overall | 0.9638 | 0.0 | 1.0 | 0.6854 | 0.0685 | 0.0344 | 119 | 0 | 1
stroke | interactions | overall | 0.9638 | 0.0 | 1.0 | 0.7802 | 0.0942 | 0.0338 | 119 | 0 | 1
