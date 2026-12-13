# MobileIQ - Mobile Product Segmentation & Recommendation (Streamlit)

Five pages: Overview, Product Segmentation, Explore Mobiles, AI Recommendations, Analytics & Insights.
Everything shown comes from YOUR saved Colab results (K-Means segments, cosine-similarity matrix, cleaned reviews).
No model files or data are included in this zip - you add them yourself.

## 1. Folder structure
```
mobile_segmentation_app/
├── app.py
├── requirements.txt
├── .streamlit/config.toml
├── data/            <- put mobile_reviews_cleaned.csv here
├── model_files/     <- unzip your Colab model_files.zip here
├── utils/
└── views/
```

## 2. Add your files
1. Unzip your Colab `model_files.zip`. Copy these 7 files into `model_files/`:
   `kmeans_model.pkl, scaler_cluster.pkl, scaler_rec.pkl, label_encoders.pkl, config.pkl, similarity_matrix.csv, product_segments.csv`
2. Copy `mobile_reviews_cleaned.csv` (saved in Colab Cell 10) into `data/`.
   (If the file has a different name, rename it to `mobile_reviews_cleaned.csv`.)

If a file is missing, the app shows a setup screen that lists exactly what is missing.

## 3. Run (VS Code terminal)
```
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:8501

## 4. Important
- Use the SAME scikit-learn version as Colab (printed in Colab Cell 48, also stored in `config.pkl`).
  Example: `pip install scikit-learn==1.6.1`
- The recommender page re-uses your notebook logic: cosine similarity, same segment first, then similarity.
- Segment names (Budget / Mid-range / Premium) come from `config.pkl`, not hard-coded.

## 5. Troubleshooting
- "Setup needed" screen -> a file is missing or misnamed (see list on screen).
- Pickle / version warning -> install the same scikit-learn version as Colab.
- Page looks plain -> make sure `.streamlit/config.toml` was kept.
