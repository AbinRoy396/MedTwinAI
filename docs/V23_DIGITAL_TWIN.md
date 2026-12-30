# V2.3 simulation state

A simulation now stores up to 30 recent dated chart categories alongside the original measured series. Reject chart identity mismatches and exclude future or late-recorded events. For available medication records, check start and stop independently. Never infer ingestion. Dates use the existing UTC convention. Entries can repeat across source records. No free-text notes, drug names or prediction values enter the new field. Earlier snapshots explicitly lack historical entries. The existing fingerprint covers measurement inputs only.

Longitudinal modality completeness, verified exposure history, waveform and image snapshots, model disagreement and calibrated joint uncertainty remain open. The new timeline is a partial chart view. It cannot reconstruct previously deleted data.
