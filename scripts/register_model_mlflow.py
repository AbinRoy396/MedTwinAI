"""
Simple helper to register a model into MLflow Model Registry.
Requires MLFLOW_TRACKING_URI and MLFLOW_EXPERIMENT_ID (or will use defaults).

Usage:
  python scripts\register_model_mlflow.py --model-path ai/models/cxr_model_chexpert.pt --name medtwin-cxr
"""
import argparse
import os

try:
    import mlflow
except Exception:
    mlflow = None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model-path', required=True)
    p.add_argument('--name', required=True)
    args = p.parse_args()

    if mlflow is None:
        print('mlflow not installed in environment. Install with `pip install mlflow`')
        return

    model_uri = f'file://{os.path.abspath(args.model_path)}'
    print('Registering model from', model_uri)

    try:
        client = mlflow.tracking.MlflowClient()
        result = client.create_registered_model(args.name)
    except Exception:
        # model might already exist
        pass

    mv = mlflow.register_model(model_uri, args.name)
    print('Registered model. Version:', mv.version)


if __name__ == '__main__':
    main()
