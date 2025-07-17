import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import pickle

# Load dataset
df = pd.read_csv("fake_or_real_news.csv")
X = df['text']
y = df['label']

# Convert text to TF-IDF vectors
tfidf = TfidfVectorizer(stop_words='english')
X_tfidf = tfidf.fit_transform(X)

# Train ML model
model = LogisticRegression()
model.fit(X_tfidf, y)

# Save model & vectorizer
with open("model.pkl", "wb") as f:
    pickle.dump((tfidf, model), f)

# Test prediction
sample = "Aliens demand salary from Indian government"
X_sample = tfidf.transform([sample])
pred = model.predict(X_sample)
print(f"🧠 Prediction: {pred[0]}")
