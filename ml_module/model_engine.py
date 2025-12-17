import pickle
import os
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from app.models import Customer, UnstructuredDocSource, ExtractedFact
from app import db # Need access to DB to query data

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved_model.pkl')

def train_model():
    """
    Trains a simple Random Forest model to predict Risk Rating.
    X: Features derived from Extracted Facts (e.g., number of risk keywords).
    Y: Customer Risk Rating.
    """
    print("Training Data-Driven Model...")
    
    # 1. Prepare Data
    # For simulation, we will fetch all customers who have documents
    # join Customer -> UnstructuredDocSource -> ExtractedFacts
    
    results = db.session.query(Customer, ExtractedFact).select_from(Customer).join(UnstructuredDocSource).join(ExtractedFact).all()
    
    # Organize data by customer
    customer_features = {}
    
    for customer, fact in results:
        if customer.id not in customer_features:
            customer_features[customer.id] = {
                'risk_rating': customer.risk_rating,
                'risk_word_count': 0,
                'has_revenue_data': 0
            }
        
        # Simple Feature Engineering
        if fact.fact_type == 'Risk Factors Found':
            # rudimentary count of commas to estimate number of words
            count = fact.fact_value.count(',') + 1
            customer_features[customer.id]['risk_word_count'] += count
        elif fact.fact_type == 'Revenue':
            customer_features[customer.id]['has_revenue_data'] = 1

    # Convert to Lists
    X = []
    Y = []
    
    for cid, data in customer_features.items():
        # Features: [risk_word_count, has_revenue_data]
        X.append([data['risk_word_count'], data['has_revenue_data']])
        Y.append(data['risk_rating'])
        
    # [CRITICAL Fix for End-to-End Demo]
    # Inject Synthetic Ground Truth to anchor the model.
    # Without this, if we upload a "Bad Doc" to a "Good Customer", the model learns 
    # that "Bad Doc = Good Rating" (Feedback Loop).
    # We must force it to respect the features.
    
    # 1. Extreme Safe: No risk words, Has Revenue -> Risk 1.0
    for _ in range(5): # Weight it heavily
        X.append([0, 1])
        Y.append(1.0)
        
    # 2. Extreme Risky: Many risk words (e.g. 5), No Revenue -> Risk 5.0
    for _ in range(5):
        X.append([5, 0])
        Y.append(5.0)
        
    # [NEW] 2b. High Risk Giant: High Revenue BUT Many Risk Words -> Risk 4.8+
    # This teaches model that revenue doesn't excuse fraud/bankruptcy
    for _ in range(5):
        X.append([6, 1]) # 6 risk words, has revenue
        Y.append(4.9)
        
    # 3. Moderate Risky: Some risk words (2), Has Revenue -> Risk 3.0
    for _ in range(3):
        X.append([2, 1])
        Y.append(3.0)
        
    # Handle case with no data (for robust code in early stage)
    if not X:
        print("Not enough data to train. Generating dummy model.")
        X = [[0, 0], [5, 1], [10, 0]]
        Y = [2.0, 3.5, 4.5] # Dummy
        
    X = np.array(X)
    Y = np.array(Y)
    
    # 2. Train Model
    clf = RandomForestRegressor(n_estimators=100, random_state=42) # Increased estimators
    clf.fit(X, Y)
    
    # 3. Save Model
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(clf, f)
        
    print(f"Model saved to {MODEL_PATH}")
    return True

def predict_risk(risk_word_count, has_revenue_data=1):
    """
    Predicts risk rating based on features.
    """
    if not os.path.exists(MODEL_PATH):
        return 3.0 # Default neutral risk
        
    with open(MODEL_PATH, 'rb') as f:
        model = pickle.load(f)
        
    # Input vector matches training X
    # Ensure 2D array
    prediction = model.predict([[risk_word_count, has_revenue_data]])
    return round(prediction[0], 2)
