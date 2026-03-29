from inference_sdk import InferenceHTTPClient

def detect_capacity(image_path):

    # Initialize client
    client = InferenceHTTPClient(
        api_url="https://serverless.roboflow.com",
        api_key="QVPXmJHgas2F2zw8v8WG"   # ⚠️ regenerate key
    )

    # Run inference
    result = client.infer(
        image_path,
        model_id="detection-nf5wi/10"
    )

    # Count benches
    bench_count = 0

    for pred in result["predictions"]:
        if pred["class"] == "benches" and pred["confidence"] > 0.5:
            bench_count += 1

    # Calculate capacity
    capacity = bench_count * 2

    return capacity