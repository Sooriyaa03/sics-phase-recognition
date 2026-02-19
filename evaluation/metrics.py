import numpy as np
from sklearn.metrics import (
    confusion_matrix,
    roc_auc_score,
    average_precision_score
)


# --------------------------------------------------
# Edit score (normalized Levenshtein, 0–100)
# --------------------------------------------------
def edit_score(y_true, y_pred):
    """
    Normalized edit score (%) as used in MS-TCN++ paper
    """

    def levenshtein(p, y):
        m, n = len(p), len(y)
        D = np.zeros((m + 1, n + 1))
        for i in range(m + 1):
            D[i, 0] = i
        for j in range(n + 1):
            D[0, j] = j

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                cost = 0 if p[i - 1] == y[j - 1] else 1
                D[i, j] = min(
                    D[i - 1, j] + 1,
                    D[i, j - 1] + 1,
                    D[i - 1, j - 1] + cost
                )
        return D[m, n]

    def compress(seq):
        out = [seq[0]]
        for i in range(1, len(seq)):
            if seq[i] != seq[i - 1]:
                out.append(seq[i])
        return out

    y_true_c = compress(y_true)
    y_pred_c = compress(y_pred)

    dist = levenshtein(y_pred_c, y_true_c)
    score = (1 - dist / max(len(y_true_c), len(y_pred_c))) * 100.0

    return score


# --------------------------------------------------
# Sensitivity & Specificity (macro)
# --------------------------------------------------
def sensitivity_specificity(y_true, y_pred, num_classes):
    cm = confusion_matrix(
        y_true,
        y_pred,
        labels=list(range(num_classes))
    )

    sensitivities = []
    specificities = []

    for i in range(num_classes):
        TP = cm[i, i]
        FN = cm[i, :].sum() - TP
        FP = cm[:, i].sum() - TP
        TN = cm.sum() - (TP + FN + FP)

        sens = TP / (TP + FN + 1e-8)
        spec = TN / (TN + FP + 1e-8)

        sensitivities.append(sens)
        specificities.append(spec)

    return float(np.mean(sensitivities)), float(np.mean(specificities))


# --------------------------------------------------
# ROC-AUC & PR-AUC (macro, OVR)
# --------------------------------------------------
def roc_pr_auc(y_true, y_probs, num_classes):
    """
    y_probs shape: (T, num_classes)
    """

    y_true_oh = np.eye(num_classes)[y_true]

    roc_auc = roc_auc_score(
        y_true_oh,
        y_probs,
        average="macro",
        multi_class="ovr"
    )

    pr_auc = average_precision_score(
        y_true_oh,
        y_probs,
        average="macro"
    )

    return float(roc_auc), float(pr_auc)
