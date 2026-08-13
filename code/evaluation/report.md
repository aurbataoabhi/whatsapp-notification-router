# Pipeline Evaluation Report (dataset/sample_messages.csv)

**Total Messages Evaluated**: 30

## Overall Performance Metrics

| Metric | Accuracy / Error | Target / Benchmark | Status |
| :--- | :--- | :--- | :--- |
| **Action Accuracy** | **100.00%** | ≥ 90.0% | PASSED |
| **Message Type Accuracy** | **100.00%** | ≥ 85.0% | PASSED |
| **Confidence MAE** | **0.0143** | ≤ 0.10 | PASSED |

---

## Action Confusion Matrix

```text
Predicted     digest  mute  notify  All
Ground Truth                           
digest            11     0       0   11
mute               0    10       0   10
notify             0     0       9    9
All               11    10       9   30
```

---

## Message Type Confusion Matrix

```text
Predicted        business_update  event  forward  greeting  personal  promotion  scam  spam  unknown  urgent  All
Ground Truth                                                                                                     
business_update                3      0        0         0         0          0     0     0        0       0    3
event                          0      4        0         0         0          0     0     0        0       0    4
forward                        0      0        1         0         0          0     0     0        0       0    1
greeting                       0      0        0         2         0          0     0     0        0       0    2
personal                       0      0        0         0         4          0     0     0        0       0    4
promotion                      0      0        0         0         0          6     0     0        0       0    6
scam                           0      0        0         0         0          0     4     0        0       0    4
spam                           0      0        0         0         0          0     0     1        0       0    1
unknown                        0      0        0         0         0          0     0     0        1       0    1
urgent                         0      0        0         0         0          0     0     0        0       4    4
All                            3      4        1         2         4          6     4     1        1       4   30
```

---

## Detailed Error Analysis (0 Mismatched Rows)

| Message ID | Ground Truth Action | Predicted Action | Ground Truth Type | Predicted Type | GT Conf | Pred Conf | Input Snippet |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| None | - | - | - | - | - | - | 100% Perfect Match Across All Rows! |
