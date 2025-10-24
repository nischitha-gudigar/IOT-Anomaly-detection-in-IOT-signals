What does my current code do?
✅ Loads multiple trained IsolationForest models from a single .pkl file
✅ Processes sensor_data.csv containing multiple sensor types (sensor_name)
✅ Detects anomalies per sensor using the correct model
✅ Sends detected anomalies via MQTT
✅ Archives the processed CSV file with a timestamp to avoid reprocessing

Execution:
python3 train_model.py              # Train model
python3 sensor_simulator.py &       # Simulate data (optional)
python3 detect_anomalies.py         # Detect anomalies


1. n_estimators=100
Number of isolation trees in the ensemble (think of this like the number of decision trees in a random forest).

More trees = better accuracy but more computation.

100 is a common default — good balance for small-to-medium datasets.

2. contamination=0.01
Estimated proportion of anomalies in your dataset.

Important because:

It sets the threshold for deciding what is an anomaly.

0.01 means the model expects ~1% of your data to be outliers.

Tune this value based on what you know about your system.

Important: If you set this too low or too high, you may miss anomalies or flag too many normal points.

3. random_state=42
Sets the random seed for reproducibility.

42 is arbitrary; it's a convention in Python examples.

Useful if you want the same results every time you train the model (important for debugging/testing)