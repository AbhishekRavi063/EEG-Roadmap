# Day 17: Simple Machine Learning 

## Theoretical Summary
A Brain-Computer Interface requires the computer to look at your brain data and make a clear decision: e.g., "Left" or "Right" / "Focus" or "Relax".
Machine Learning is how we teach the computer to make that decision.

The simplest possible BCI classifier is the **K-Nearest Neighbors (KNN)** algorithm.

Here is how it works:
1. **Training Phase:** We tell the user to "Focus" 50 times, run our feature extractor, and plot those 50 trials as 50 dots on a graph labeled "Class 0" (Red dots). Then they "Relax" 50 times, and we plot 50 "Class 1" (Blue dots).
2. **Testing Phase:** We record 5 seconds of fresh, unknown brain data, extract the features, and drop that single new dot onto the graph. KNN simply looks at the 3 nearest dots surrounding it. If 2 of them are Red, the algorithm decides the new data must be "Focus"!

## The Code
In `knn_classifier.py`, we construct a fake dataset of 100 trials (Features: Alpha Power vs Beta Power). We train a KNN model using Scikit-Learn to draw the invisible boundary between "Focus" and "Relax", and test it on brand new data!

**Usage:**
```bash
pip install scikit-learn
python knn_classifier.py
```
