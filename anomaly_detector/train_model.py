from memory_profiler import memory_usage
from sklearn.ensemble import IsolationForest
import pandas as pd
import joblib
import os

def main():
    # Load and clean data
    df = pd.read_csv('sensor_data.csv')
    df['value'] = pd.to_numeric(df['value'], errors='coerce')
    df = df.dropna(subset=['value'])

    # Dictionary to store models for each sensor type
    models = {}

    # Loop through each unique sensor_name (e.g., Vibration, Temperature, Acoustic)
    for sensor_type in df['sensor_name'].unique():
        print(f"\n Processing sensor type: {sensor_type}")
        df_sensor = df[df['sensor_name'] == sensor_type]
        X = df_sensor[['value']]

        if X.shape[0] < 10:
            print(f"Skipping '{sensor_type}' — not enough data ({X.shape[0]} samples)")
            continue

        # Estimate model size
        max_samples = min(256, X.shape[0])
        tree_size = max_samples * 50  # bytes
        estimated_size_mb = 100 * tree_size / (1024 * 1024)
        print(f"Estimated model size: {estimated_size_mb:.2f} MB")

        # Train IsolationForest model with memory profiling
        model = IsolationForest(n_estimators=100, contamination=0.03, random_state=42)
        def train(): return model.fit(X)
        mem_train = memory_usage(train, interval=0.1)
        print(f"Peak RAM during training: {max(mem_train) - min(mem_train):.2f} MB")

        # Predict (to prepare for profiling prediction memory)
        model.predict(X)
        def predict(): model.predict(X)
        mem_pred = memory_usage(predict, interval=0.1)
        print(f"Peak RAM during prediction: {max(mem_pred) - min(mem_pred):.2f} MB")

        # Store model in dictionary
        models[sensor_type] = model

    # Save all models to one file
    joblib.dump(models, 'all_isolation_forest_models.pkl')
    disk_size = os.path.getsize('all_isolation_forest_models.pkl') / (1024 * 1024)
    print(f"\n All models saved to 'all_isolation_forest_models.pkl and the Disk size of model' ({disk_size:.2f} MB)")

if __name__ == '__main__':
    main()
