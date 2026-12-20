# Prespecified development studies

Freeze at registration. Single CPU sweep per arm, no test partitions. Stop at five folds or integrity error. V2.3 data definitions and controls retained. Reject improvements with worse sensitivity or specificity and require external replication for any promotion.

- PneumoniaMNIST training and validation. Test whether masking training rims on half of images or standardizing intensity reduces background sensitivity against fixed controls. Test zero, random background, JPEG and half-resolution shifts. Fixed logistic, threshold .5. Minutes on CPU.
- PTB-XL development. Incorrect calls after aVR loss motivate moderate dropout on 20 percent of noisy copies. Preserve paired control noise and folds, .34 threshold. Assess clean specificity, drift, noise, clipping, resampling and missing channels offline. Minutes on CPU.
- Missingness bias. Within historical development partitions compare standard logistic with training-fold median imputation without flags, grouped five outer and three calibration folds. For prior stroke ablate age and test age interactions on younger subjects. No confirmation. Minutes on CPU.
- Fixed GRU validation replay. Count delays and missed stays with one or two high hours, with and without six-hour spacing and trailing mean. No training or threshold search.
