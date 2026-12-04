# PhysioNet sepsis dataset manifest

Phase 25 plans a deterministic 2,400-record subset (1,200 per public training directory), with a 1 MiB limit per record and a 5 GB budget. Destination is `D:/MedTwinAI-phase25/data/sepsis` outside Git. The task is an ICU hourly benchmark. The official project page displays CC BY 4.0 in its access metadata, while its checksum-pinned LICENSE.txt states ODbL. Retain attribution and follow the stricter file terms for reuse or redistribution. No patient rows will be distributed. Public training files were reachable without credentials. An older aggregate archive links to a separate access request, so acquisition uses only the public training files on the provider-linked AWS bucket.

[PhysioNet edition and access](https://physionet.org/content/challenge-2019/1.0.0/) · [Training directory](https://physionet.org/content/challenge-2019/1.0.0/training/) · [Dataset license file](https://physionet.org/files/challenge-2019/1.0.0/LICENSE.txt)

## Observed download and corpus

Acquired December 4, 2026. The official public buckets listed 20,336 and 20,000 total source records. Deterministic sampling with seed 2507 selected 1,200 from each site. Downloaded 15,301,436 bytes including LICENSE.txt. All 2,400 records passed input checks. The local non-Git manifest at `D:/MedTwinAI-phase25/manifests/sepsis-files.json` contains exact per-file source URLs, lengths and SHA-256 hashes. It is used to reverify every input before fitting.

The subset contains 93,121 hourly rows from 2,400 distinct release patient files, with 171 patients and 1,625 hours positive over complete released stays. The bounded first-48-hour window contains 83,812 hours, with 911 positive hours from 99 patients. There is no verified person linkage across source institutions beyond the provider's grouping. Selected feature missingness over complete source stays is HR 8,996; SpO2 11,802; temperature 62,401; systolic pressure 13,391; mean pressure 11,280; respiratory rate 14,068; WBC 87,227; lactate 90,745. The model also uses age as recorded.
