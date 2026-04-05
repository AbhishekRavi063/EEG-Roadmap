# Day 18: Support Vector Machines (SVM) Pipeline

## Theoretical Summary
While KNN is great for beginners, a Brain-Computer Interface engineer's heavy-hitter is the **Support Vector Machine (SVM)**. Instead of looking at neighboring dots, an SVM mathematically draws a complex, multidimensional "fence" (a hyperplane) directly through the empty space between the classes. Anything that lands on the left of the fence is Class 0, anything on the right is Class 1.

Because EEG data spans across wildly different mathematical scales (e.g., Delta power might be 200.0, while Gamma power is only 2.0), Machine Learning models often get "confused" and ignore small numbers. To solve this, professional pipelines use a **Standard Scaler** to crush all features into identical scales *before* feeding them to the SVM.

## The Code
In `svm_pipeline.py`, we construct our first true "Scikit-Learn Pipeline". A Pipeline chains multiple steps together (1. Scale the Data, 2. Train the SVM Model), guaranteeing that our BCI system operates flawlessly without leaking information between trials.

**Usage:**
```bash
python svm_pipeline.py
```
