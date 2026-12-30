# V3.1 ecg research

The new [five-fold CNN](../scripts/v31_ecg.py) uses PTB-XL development arrays from V2.5. Seeds 250 through 254, AdamW .002, batch 64, eight epochs, additive training noise SD .10. Evaluated at .50, with separate .25 noise and .75 gain conditions. The 1,447 clean subjects yielded sensitivity .8415, specificity .8256 and AUROC .908. Compared with the previous plain CNN, 92 improved and 103 worsened, exact paired p=.474 assuming retained order. Three fewer misses cost fourteen extra false alarms.

Added test noise reduced specificity to .793. Gain reduction raised accuracy to .858 but increased misses to 111. Quality-only analysis retained 1,413 subjects. No device, rhythm or five-output inference claim. No proven per-record alignment beyond the shared historical producer. [All conditions](../ai/evaluation/v31/candidates/ecg.json). Automated diagnosis remains withheld.
