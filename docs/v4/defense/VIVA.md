# MedTwinAI viva preparation

## MedTwinAI research edition

1. **What is the project goal?** Decide which research outputs have adequate supporting evidence.

2. **Who should use this edition?** Researchers working with controlled or synthetic inputs.

3. **What is the unit of the audit?** One original model instance with its own provenance.

4. **Why keep unsuccessful runs?** They reveal hazards and prevent selective reporting.

5. **What was newly measured?** The equal-weight combination of retained ECG scores.

## Evidence hierarchy

6. **What does technical PASS mean?** The recorded engineering checks succeeded for that artifact.

7. **What does numerical PASS require?** Meeting the task-specific benchmark policy.

8. **What does independence require?** Compatible outcomes and documented separation from development and selection.

9. **What is BLOCKED?** A missing prerequisite prevents a defensible decision.

10. **Why avoid universal accuracy cutoffs?** Prevalence and consequences differ between tasks.

## Registry

11. **How many technical passes exist?** Twenty-five of twenty-eight.

12. **How many numerical passes exist?** Six.

13. **How many independent passes exist?** Zero.

14. **Why retain SHA-256 digests?** To check whether artifact bytes changed.

15. **Where are decisions stored?** In ai/evaluation/v3/registry.csv and its JSON counterpart.

## Study design

16. **Why split by patient?** Repeated recordings could otherwise leak identity across partitions.

17. **Why hold out a site?** To assess changes in acquisition and population.

18. **Why fit imputers inside folds?** Validation distributions would influence training statistics otherwise.

19. **What makes a test exposed?** Its information has influenced development or interpretation.

20. **Can a new seed restore independence?** No. The records remain exposed.

## Selective prediction

21. **What is coverage?** Accepted requests divided by eligible requests.

22. **What is selective risk?** Errors among accepted predictions divided by accepted count.

23. **What happens at zero coverage?** Selective risk is undefined.

24. **What was the exploratory coverage floor?** Seventy percent.

25. **What should follow abstention?** An explicit unresolved state with a defined review path.

## Missing data

26. **What did the CKD ablation remove?** Diagnostic laboratory features in one comparison.

27. **How predictive was missingness alone?** Its historical AUROC was 0.856.

28. **What can missingness encode?** Local ordering practices or access to tests.

29. **Why collect result times?** A late result may leak future information.

30. **How much coverage survived complete-case filtering under masking?** At most 13.1 percent.

## ECG experiment

31. **Which ECG cohort was used?** PTB-XL development subjects.

32. **How many subjects contributed?** 1,447 with one binary reference each.

33. **How many positive labels were present?** 650.

34. **Why compare a residual network?** To measure whether skip connections change the error balance.

35. **What did averaging learn?** No new parameters. Each input received weight one half.

## ECG operating point

36. **What cutoff was used?** A probability of 0.50.

37. **How many positives did averaging recover on net?** Nine relative to the plain network.

38. **What was the added alarm burden?** Twenty-one extra false positives.

39. **What was the final confusion matrix?** TN 651, FP 146, FN 97 and TP 553.

40. **Why reject automatic promotion?** More errors overall and no independent confirmation.

## Paired inference

41. **Why use a paired test?** Both methods classify the same subjects.

42. **How many correctness changes occurred?** Ninety-four against the plain network.

43. **Which direction dominated?** Fifty-three losses exceeded forty-one gains.

44. **What does p = 0.256 establish?** The observed imbalance does not reject equal discordance probabilities at 0.05.

45. **Does this establish equivalence?** No. A margin and adequately precise comparison are required.

## Calibration

46. **What does AUROC measure?** Ranking of positive versus negative examples with half credit for ties.

47. **What does precision measure?** The fraction of predicted positives that are true positives.

48. **What is the Brier score?** Mean squared error of predicted probabilities.

49. **What is binned calibration error?** A weighted average of gaps between predicted and observed rates within bins.

50. **Why report average precision?** It characterizes precision across recall levels under the observed prevalence.

## Attribution

51. **What baseline was used for attribution?** Both component scores set to 0.5.

52. **What is the contribution formula?** Half the component deviation from 0.5.

53. **Why is the formula exact?** A linear average has no interaction between components.

54. **Can this locate a waveform abnormality?** No. Only two model outputs are explained.

55. **What would change the explanation?** A different reference value or combination rule.

## Imaging

56. **Why perturb image borders?** To probe dependence on peripheral cues.

57. **What was exchanged?** A two-pixel rim from development images.

58. **How many validation images were reused?** 393.

59. **What happened to clean misses?** They rose from ten to thirteen.

60. **Does a near hash prove patient overlap?** No. It identifies a pair for review.

## Temporal alerts

61. **What was the temporal resampling unit?** A stay.

62. **Why normalize by patient-days?** Monitoring durations vary.

63. **What did persistence require?** Two hours of sustained evidence.

64. **What was the false-alert reduction?** 0.194 per patient-day in the historical comparison.

65. **Why is onset essential?** Lead time requires a clinical reference timestamp.

## Stroke status

66. **What did the stroke target represent?** Reported prior stroke status.

67. **Why was accuracy misleading?** All 119 positives were missed at 0.50.

68. **What was sensitivity at that cutoff?** Zero.

69. **What happened below age sixty at 0.03?** The balanced variant found 15 positives with 303 false alarms.

70. **What would make the task prospective?** A dated baseline and verified subsequent incident outcomes.

## External evidence

71. **How many external engineering records were sampled?** Twenty-four.

72. **Why were only nineteen scores obtained?** Four quality abstentions and one unresolved processing failure.

73. **Why are rhythm codes insufficient?** They do not exclude other diagnostic findings.

74. **Does a public mirror provide new patients?** Duplicated records remain the same observations.

75. **What is needed before image transfer?** Lawful access, patient reconciliation and compatible acquisition and labels.

## Longitudinal twin

76. **What does the twin summarize?** Time-stamped observations and separate hypothetical trajectories.

77. **What is a cutoff?** The latest time at which information may enter a snapshot.

78. **Does a multiplier simulate treatment benefit?** No. It changes a mathematical trajectory.

79. **Are displayed scenario bounds calibrated?** No measured coverage guarantee exists.

80. **What supports non-pointer navigation?** Keyboard rotation and textual organ descriptions.

## Multimodal linkage

81. **Why verify encounters as well as patients?** One patient can have unrelated visits.

82. **Which modalities can the gate represent?** ECG, image, laboratory and medication evidence.

83. **How is duplicate evidence handled?** The inventory rejects repeated references under its identity checks.

84. **What should a missing modality produce?** An explicit absence instead of fabricated values.

85. **How should fusion be judged?** Compare against single modalities on the same eligible population.

## Engineering integrity

86. **What was wrong with a string roster?** Iteration produced characters instead of complete identifiers.

87. **Why reject duplicate JSON keys?** Different parsers can resolve conflicting entries differently.

88. **Why three hash bands?** Two changed bits must leave one band unchanged.

89. **Why check exact Hamming distance?** Equal bands can occur in otherwise dissimilar hashes.

90. **What is the worst case?** Dense buckets of distinct hashes can still require quadratic comparison.

## Verification

91. **How many local backend tests passed?** 798 in the recorded full run.

92. **How many were skipped?** 119.

93. **How many browser widths were checked?** Originally six. V3.1 exercised nine from 320 to 1920 pixels.

94. **What does the synthetic fixture protect?** It avoids using patient records for the browser demonstration.

95. **What does CI leave unresolved?** Clinical utility and real-world performance remain unmeasured.

## Release decision

96. **Can the five-output ECG checkpoint diagnose patients?** Automated diagnosis remains withheld.

97. **Can a medication rule establish ML accuracy?** Rule-derived outcomes would be circular evidence.

98. **Where should replacement scores go?** Into separate versioned candidate evidence.

99. **Who can authorize a pilot?** The responsible organization after applicable reviews and approvals.

100. **What is the next scientific priority?** Lock endpoints and obtain an untouched patient-separated cohort.

## V3.1 research defense

101. **How was the tree budget bounded?** Two leaf sizes and 160 trees with grouped inner selection.

102. **Why did the liver cutoff fail?** Its specificity gain came with 109 additional misses versus the same trees at 0.50.

103. **Why is the later CDC cycle useful?** It tests a locked rule under temporal shift with a compatible reported-history question.

104. **Why is zero SEQN overlap insufficient?** Survey respondent identifiers cannot prove cross-cycle person independence.

105. **Which frozen model missed more reported cases?** Model 28 missed 161 while model 21 missed 43.

106. **How can similar AUROC coexist with very different sensitivity?** AUROC summarizes rankings across cutoffs. Sensitivity is measured at a specific cutoff.

107. **Does a flat rim prove an acquisition problem?** No. The detector only identifies constant pixel values.

108. **What was the ECG noise tradeoff?** Training with noise reduced clean misses by three but added fourteen false alarms versus the plain CNN.

109. **How many model probes used permutation attribution?** Nineteen with sixteen sampled permutations and their reversals.

110. **Can exact reconstruction guarantee stable contributions?** No. Different paths can allocate the same total differently.

111. **Why keep the missing interaction class blocked?** Reordering probabilities cannot create an untrained class.

112. **What did alert smoothing change?** One detection came earlier and one later. False alerts fell by seventeen.

## V4 research defense

113. **Why were 43 records omitted from fixed-horizon scoring?** They were event-free at last observation before day 90. Their day-90 outcome is unknown.

114. **How did you use incomplete records?** They remain in the survival risk set until censoring.

115. **What failed despite higher AUROC?** The 90% prediction-set coverage requirement. Observed coverage was 222/256.

116. **How many deaths would a singleton-only policy defer?** Thirty-two among 79 ambiguous sets.

117. **Why keep persistence?** The shrunk trend had greater absolute error at all four synthetic horizons.

118. **What does checksum verification establish?** Byte-level agreement with the manifest. It cannot verify labels or patient linkage.

119. **Why compute gradients on CPU?** The tested CUDA pooling backward operation lacked deterministic support.

120. **Who can authorize real evaluation?** The approved independent custodian and review process. Software checks cannot grant authorization.
