import numpy as np, matplotlib.pyplot as plt

def cm_plot(counts, title, fname, recall, precision):
    # counts = [[TN, FP],[FN, TP]]  (rows=Actual, cols=Predicted)
    cm = np.array(counts)
    fig, ax = plt.subplots(figsize=(5,4.5))
    im = ax.imshow(cm, cmap="Blues")
    labels = ["notfall","fall"]
    ax.set_xticks([0,1]); ax.set_yticks([0,1])
    ax.set_xticklabels(labels); ax.set_yticklabels(labels)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    ax.set_title(title, fontweight="bold")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i,j]), ha="center", va="center",
                    fontsize=20, color="white" if cm[i,j]>cm.max()/2 else "black")
    plt.figtext(0.5, -0.02, f"Fall recall: {recall}   |   Fall precision: {precision}",
                ha="center", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(fname, dpi=150, bbox_inches="tight")
    print("saved", fname)

# CNN real-only: TN=1343 FP=13 FN=8 TP=501
cm_plot([[1343,13],[8,501]], "CNN — Real-Only Test Set",
        "cnn_confusion.png", "98%", "97%")

# LSTM real-only: TN=1245 FP=28 FN=8 TP=84
cm_plot([[1245,28],[8,84]], "LSTM — Real-Only Test Set",
        "lstm_confusion.png", "91%", "75%")
