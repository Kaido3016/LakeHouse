# Endpoint samples

`endpoint-request.json` uses the Azure ML MLflow **split-orientation** request contract.
It contains the first row of scikit-learn's bundled breast-cancer dataset and no
personal or client data. `endpoint-response.json` is the expected class from the
checked model; smoke tests validate response shape and row count rather than fixing
a business decision to a particular class label.
