# Restricted data boundary

Personal VinDr access and signed agreement reported by owner. General PhysioNet credential approval unconfirmed. [PhysioNet v1.0.0](https://physionet.org/content/vindr-pcxr/1.0.0/) confirms 9,125 studies and 7,728/1,397 partitions. File sizes of 23.4/34.1 GB are owner estimates. Anonymous file listing did not confirm sizes or checksum paths. Do not stage both archive and extraction on 46.27 GiB free. [License](https://physionet.org/content/vindr-pcxr/view-license/1.0.0/) restricts access to the licensee, requires security and lawful scientific use, prohibits identification and requires reporting possible identifiers. Publication code should be open. [MIMIC-IV-ECG](https://physionet.org/content/mimic-iv-ecg/1.0/) remains open under ODbL. Previously sampled recordings have no new adjudicated labels.

Prepared an empty owner and SYSTEM directory outside Git. This workspace has AI access and cannot certify isolation, encryption or institutional authorization. No restricted download or record inspection here. No new clinical cohort acquired.

## Licensee only

Close AI tools and remote sharing. Use a separately controlled encrypted environment without syncing, logging of inputs or shared backups. Verify local access isolation, approval and the project file listing in the signed-in browser. Confirm the directory ACL and free space. From a trusted local checkout with Python 3.12, NumPy and Pillow, request only the official checksum list first.

```powershell
python -m scripts.v24_vindr manifest
```

The standalone client expects SHA256SUMS.txt and uses a hidden password prompt, fixed HTTPS host, no redirects and file hashes. Real authentication and layout untested. Stop on mismatch. Inspect locally. No confirmation labels are requested. Only after eligibility sign-off and file layout verification use the corresponding image partition command below. A repeated invocation resumes partial files. Complete counts and SHA-256 checks cover selected image files only. No ZIP extraction or completeness claim for the archive.

```powershell
python -m scripts.v24_vindr train
python -m scripts.v24_vindr test
```

Do not upload manifests, paths, raw logs, credentials, identifiers, images or outcomes to AI tools. Only independently cleared aggregate results may leave the environment.
